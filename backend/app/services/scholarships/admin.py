"""Admin side of the Scholarships module: CRUD with change logs, verification, review queue,
collector candidates, duplicate detection and manual data-collection runs."""

import asyncio
import difflib
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.scholarship import (
    Scholarship,
    ScholarshipCandidate,
    ScholarshipChangeLog,
    ScholarshipReviewItem,
    ScholarshipSyncLog,
)
from app.schemas.scholarship import (
    AdminScholarshipDetail,
    AdminScholarshipItem,
    AdminStats,
    ChangeLogOut,
    DuplicatePair,
    ReviewItemOut,
    SyncLogOut,
)
from app.services.common import ManualRun, apply_changes, slugify
from app.services.scholarships.catalog import get_scholarship, to_detail, to_list_item
from app.services.scholarships.collector import RUN_LOCK, ScholarshipCollector, normalise_name
from app.services.scholarships.eligibility import RULE_KEYS
from app.services.scholarships.embeddings import get_embedder
from app.services.scholarships.links import classify_link
from app.services.scholarships.matching import refresh_embeddings
from app.services.scholarships.seed import denormalise_rules
from app.services.scholarships.status import compute_statuses

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
DUPLICATE_NAME_RATIO = 0.9      # blocks creating/renaming to a near-identical name
DUPLICATE_REPORT_RATIO = 0.85   # pairs listed for the admin to review


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _validate(data: dict) -> None:
    """Links must be official or vouched for; dates in order; only known eligibility rule keys."""
    for key in ("official_url", "apply_url", "source_url"):
        if data.get(key):
            ok, reason = classify_link(data[key], data.get("link_vouched_by"))
            if not ok:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{key}: {reason}")
    if data.get("opening_date") and data.get("deadline") and data["deadline"] < data["opening_date"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "deadline cannot be before opening_date.")
    rules = data.get("eligibility_rules")
    if rules is not None:
        unknown = set(rules) - RULE_KEYS
        if unknown:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown eligibility rule keys: {sorted(unknown)}")


def _apply_status_rules(s: Scholarship) -> None:
    r = compute_statuses(s.program_status, s.application_status, s.opening_date, s.deadline, s.program_end_date)
    s.program_status, s.application_status = r.program_status, r.application_status


def _log(db: Session, scholarship_id: int, action: str, **fields) -> None:
    db.add(ScholarshipChangeLog(scholarship_id=scholarship_id, actor="admin", action=action, **fields))


def _name_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, normalise_name(a), normalise_name(b)).ratio()


def _duplicate_of(db: Session, name: str, exclude_id: int | None = None) -> Scholarship | None:
    for s in db.scalars(select(Scholarship)).all():
        if s.id != exclude_id and _name_similarity(name, s.name) >= DUPLICATE_NAME_RATIO:
            return s
    return None


def detail(db: Session, sid: str) -> AdminScholarshipDetail:
    s = get_scholarship(db, sid, public=False)
    return to_detail(s, AdminScholarshipDetail, is_active=s.is_active, last_checked_at=s.last_checked_at,
                     last_http_status=s.last_http_status,
                     change_logs=[ChangeLogOut.model_validate(log) for log in s.change_logs[:50]])


def stats(db: Session) -> AdminStats:
    rows = db.scalars(select(Scholarship)).all()
    today = date.today()

    def tally(attr: str) -> dict[str, int]:
        out: dict[str, int] = {}
        for s in rows:
            out[getattr(s, attr)] = out.get(getattr(s, attr), 0) + 1
        return out

    last = db.scalar(select(ScholarshipSyncLog).order_by(ScholarshipSyncLog.id.desc()).limit(1))
    return AdminStats(
        total=len(rows), active=sum(s.is_active for s in rows), by_program_status=tally("program_status"),
        by_application_status=tally("application_status"),
        pending_candidates=db.scalar(select(func.count()).where(ScholarshipCandidate.status == "pending")) or 0,
        open_review_items=db.scalar(select(func.count()).where(ScholarshipReviewItem.status == "open")) or 0,
        high_severity_review_items=db.scalar(select(func.count()).where(
            ScholarshipReviewItem.status == "open", ScholarshipReviewItem.severity == "high")) or 0,
        deadlines_next_30_days=sum(1 for s in rows if s.deadline and today <= s.deadline <= today + timedelta(days=30)),
        embedding_model=get_embedder().name, last_sync=SyncLogOut.model_validate(last) if last else None,
    )


def list_scholarships(db: Session) -> list[AdminScholarshipItem]:
    open_counts = dict(db.execute(select(ScholarshipReviewItem.scholarship_id, func.count()).where(
        ScholarshipReviewItem.status == "open").group_by(ScholarshipReviewItem.scholarship_id)).all())
    rows = sorted(db.scalars(select(Scholarship)).all(), key=lambda s: (s.country, s.name))
    return [to_list_item(s, AdminScholarshipItem, is_active=s.is_active, open_review_items=open_counts.get(s.id, 0),
                         last_checked_at=s.last_checked_at, last_http_status=s.last_http_status) for s in rows]


# ------------------------------------------------------------------ create / update / status
def create(db: Session, data: dict) -> AdminScholarshipDetail:
    data["source_url"] = data.get("source_url") or data["official_url"]
    _validate(data)
    data["slug"] = data.get("slug") or slugify(data["name"])
    dup = db.scalar(select(Scholarship).where(Scholarship.slug == data["slug"])) or _duplicate_of(db, data["name"])
    if dup:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Duplicate of existing scholarship '{dup.name}' (id {dup.id}).")
    s = Scholarship(**denormalise_rules(data))
    _apply_status_rules(s)
    db.add(s)
    db.flush()
    _log(db, s.id, "created", evidence_url=s.source_url)
    db.commit()
    refresh_embeddings(db)
    return detail(db, str(s.id))


def update(db: Session, sid: int, data: dict) -> AdminScholarshipDetail:
    s = get_scholarship(db, str(sid), public=False)
    _validate({**{k: getattr(s, k) for k in ("opening_date", "deadline", "link_vouched_by")}, **data})
    if "name" in data and data["name"].lower() != s.name.lower():
        dup = _duplicate_of(db, data["name"], exclude_id=s.id)
        if dup:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Another scholarship is already named '{dup.name}'.")
    if "eligibility_rules" in data:
        data = denormalise_rules(data)
    changes = apply_changes(s, data)
    if changes:
        _apply_status_rules(s)
        _log(db, s.id, "updated", changes=changes, evidence_url=s.source_url)
        db.commit()
        refresh_embeddings(db)
    return detail(db, str(s.id))


def delete(db: Session, sid: int) -> dict:
    db.delete(get_scholarship(db, str(sid), public=False))
    db.commit()
    return {"message": f"Deleted scholarship #{sid}."}


def verify(db: Session, sid: int, program_status: str | None, note: str | None) -> AdminScholarshipDetail:
    """Record that an administrator checked the scholarship against its official source."""
    s = get_scholarship(db, str(sid), public=False)
    new_status = program_status or ("Active" if s.program_status == "Verification Pending" else s.program_status)
    changes = {"program_status": [s.program_status, new_status]} if new_status != s.program_status else None
    s.program_status = new_status
    s.last_verified_at = _now()
    if note:
        s.verification_notes = note
    _log(db, s.id, "verified", changes=changes, note=note, evidence_url=s.source_url)
    db.commit()
    return detail(db, str(s.id))


STATUS_ACTIONS = ("activate", "deactivate", "expire")


def set_status(db: Session, sid: int, action: str) -> AdminScholarshipDetail:
    """activate / deactivate (public visibility) or expire (programme ended, window closed)."""
    if action not in STATUS_ACTIONS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown action.")
    s = get_scholarship(db, str(sid), public=False)
    if action == "expire":
        changes = {"program_status": [s.program_status, "Expired"], "application_status": [s.application_status, "Closed"]}
        s.program_status, s.application_status = "Expired", "Closed"
    else:
        active = action == "activate"
        changes = {"is_active": [s.is_active, active]}
        s.is_active = active
    _log(db, s.id, action, changes=changes)
    db.commit()
    return detail(db, str(s.id))


def apply_date_rules(db: Session) -> dict:
    """Close passed windows, open started windows and expire ended programmes now."""
    return {"updated": ScholarshipCollector(db).apply_date_rules()}


# ------------------------------------------------------------------ review queue and logs
def review_items(db: Session, item_status: str) -> list[ReviewItemOut]:
    stmt = select(ScholarshipReviewItem, Scholarship.name).outerjoin(
        Scholarship, Scholarship.id == ScholarshipReviewItem.scholarship_id)
    if item_status != "all":
        stmt = stmt.where(ScholarshipReviewItem.status == item_status)
    items = [ReviewItemOut.model_validate(r).model_copy(update={"scholarship_name": n})
             for r, n in db.execute(stmt.order_by(ScholarshipReviewItem.id.desc()).limit(500)).all()]
    return sorted(items, key=lambda i: (SEVERITY_RANK.get(i.severity, 3), -i.id))


def resolve_review_item(db: Session, item_id: int, new_status: str, note: str | None) -> ReviewItemOut:
    item = db.get(ScholarshipReviewItem, item_id)
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Review item not found.")
    item.status, item.resolution_note, item.resolved_at = new_status, note, _now()
    if item.scholarship_id:
        _log(db, item.scholarship_id, f"review_{new_status}", note=f"[{item.kind}] {note or ''}".strip())
    db.commit()
    return ReviewItemOut.model_validate(item)


def change_logs(db: Session, limit: int) -> list[ChangeLogOut]:
    rows = db.execute(select(ScholarshipChangeLog, Scholarship.name).join(Scholarship)
                      .order_by(ScholarshipChangeLog.id.desc()).limit(limit)).all()
    return [ChangeLogOut.model_validate(log).model_copy(update={"scholarship_name": n}) for log, n in rows]


def sync_logs(db: Session) -> list[ScholarshipSyncLog]:
    return list(db.scalars(select(ScholarshipSyncLog).order_by(ScholarshipSyncLog.id.desc()).limit(50)).all())


# ------------------------------------------------------------------ collector candidates
def candidates(db: Session, cand_status: str, source: str | None) -> list[ScholarshipCandidate]:
    stmt = select(ScholarshipCandidate)
    if cand_status != "all":
        stmt = stmt.where(ScholarshipCandidate.status == cand_status)
    if source:
        stmt = stmt.where(ScholarshipCandidate.source == source)
    return list(db.scalars(stmt.order_by(ScholarshipCandidate.id).limit(1000)).all())


def _reject(cand: ScholarshipCandidate, note: str | None) -> None:
    cand.status, cand.note, cand.decided_at = "rejected", note, _now()


def approve_candidates(db: Session, ids: list[int], note: str | None) -> list[ScholarshipCandidate]:
    """Publish candidates as 'Verification Pending' records (official link confirmed via the listing page).

    Duplicates and candidates whose link is neither official nor vouched for are rejected instead.
    """
    out = []
    for cand in db.scalars(select(ScholarshipCandidate).where(ScholarshipCandidate.id.in_(ids))).all():
        if cand.status != "pending":
            continue
        out.append(cand)
        if cand.duplicate_of_id or _duplicate_of(db, cand.name):
            _reject(cand, "Duplicate of an existing scholarship.")
            continue
        slug = slugify(cand.name)
        if db.scalar(select(Scholarship.id).where(Scholarship.slug == slug)):
            slug = f"{slug[:140]}-{cand.id}"
        if not classify_link(cand.url, cand.source_url)[0]:
            _reject(cand, "Rejected: link is not official and not vouched for by an official source.")
            continue
        sug = cand.suggested or {}
        s = Scholarship(
            slug=slug, name=cand.name, provider=sug.get("provider", "See official page"),
            provider_type=sug.get("provider_type", "government"), country=sug.get("country", "Multiple"),
            degree_levels=sug.get("degree_levels") or ["masters"], fields=["All fields"],
            funding_type=sug.get("funding_type", "not_verified"),
            description=f"{cand.name}. Discovered on {cand.source_url}. Details awaiting verification — see the official page.",
            official_url=cand.url, source_url=cand.source_url, link_vouched_by=cand.source_url,
            program_status="Verification Pending", application_status="Unknown",
            verification_notes=f"Approved from collector candidate #{cand.id}. {note or ''}".strip(),
        )
        db.add(s)
        db.flush()
        _log(db, s.id, "approved_candidate", evidence_url=cand.source_url, note=cand.evidence)
        cand.status, cand.scholarship_id, cand.decided_at = "approved", s.id, _now()
    db.commit()
    refresh_embeddings(db)
    return out


def reject_candidates(db: Session, ids: list[int], note: str | None) -> list[ScholarshipCandidate]:
    rows = list(db.scalars(select(ScholarshipCandidate).where(ScholarshipCandidate.id.in_(ids))).all())
    for c in rows:
        _reject(c, note or c.note)
    db.commit()
    return rows


# ------------------------------------------------------------------ duplicates
def duplicates(db: Session) -> list[DuplicatePair]:
    """Pairs with near-identical names or the same specific official link."""
    rows = db.scalars(select(Scholarship)).all()
    pairs = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            ratio = _name_similarity(a.name, b.name)
            same_link = (a.apply_url or a.official_url).rstrip("/") == (b.apply_url or b.official_url).rstrip("/") \
                and a.official_url.count("/") > 3
            if ratio >= DUPLICATE_REPORT_RATIO or same_link:
                pairs.append(DuplicatePair(a=to_list_item(a), b=to_list_item(b),
                                           similarity=round(max(ratio, 1.0 if same_link else 0), 3)))
    return sorted(pairs, key=lambda p: -p.similarity)


def merge(db: Session, keep_id: int, remove_id: int) -> dict:
    keep, remove = get_scholarship(db, str(keep_id), False), get_scholarship(db, str(remove_id), False)
    if keep.id == remove.id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Choose two different records.")
    _log(db, keep.id, "merged_duplicate", note=f"Removed duplicate #{remove.id} '{remove.name}'.")
    db.delete(remove)
    db.commit()
    return {"message": f"Kept #{keep.id}; deleted duplicate #{remove_id}."}


# ------------------------------------------------------------------ manual data-collection run
manual_run = ManualRun(RUN_LOCK)


def _refresh_embeddings_in_new_session() -> None:
    db = SessionLocal()
    try:
        refresh_embeddings(db)
    finally:
        db.close()


async def _run_collector() -> None:
    db = SessionLocal()
    try:
        await ScholarshipCollector(db).run(trigger="manual")
        await asyncio.to_thread(_refresh_embeddings_in_new_session)
    finally:
        db.close()


def start_collection_run() -> bool:
    """Start a data-collection run in the background; False if one is already running."""
    return manual_run.start(_run_collector)
