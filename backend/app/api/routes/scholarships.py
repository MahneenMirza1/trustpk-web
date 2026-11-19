"""Public and admin API for the Scholarships module."""

import asyncio
import difflib
import logging
import math
import re
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.routes.schemes import require_admin
from app.db.database import SessionLocal, get_db
from app.models.scholarship import (
    FUNDING_TYPES,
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
    CandidateDecision,
    CandidateOut,
    ChangeLogOut,
    DashboardStats,
    DuplicatePair,
    EligibilityOut,
    MatchItem,
    MatchRequest,
    MatchResponse,
    MergeRequest,
    ResolveRequest,
    ReviewItemOut,
    ScholarshipDetail,
    ScholarshipFilters,
    ScholarshipListItem,
    ScholarshipsListResponse,
    ScholarshipUpdate,
    ScholarshipWrite,
    StudentProfile,
    SyncLogOut,
    VerifyRequest,
)
from app.services.scholarships.collector import RUN_LOCK, ScholarshipCollector, normalise_name
from app.services.scholarships.embeddings import get_embedder, normalise_similarity
from app.services.scholarships.links import classify_link
from app.services.scholarships.matching import (
    FieldSimilarity,
    combined_relevance,
    evaluate_profile,
    recommend,
    refresh_embeddings,
    similarities,
)
from app.services.scholarships.seed import denormalise_rules
from app.services.scholarships.status import compute_statuses, deadline_info

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/scholarships", tags=["Scholarships"])
admin_router = APIRouter(prefix="/api/admin/scholarships", tags=["Scholarships Admin"])

APP_ORDER = {"Open": 0, "Upcoming": 1, "Unknown": 2, "Closed": 3}
FUNDING_ORDER = {"fully_funded": 0, "partially_funded": 1, "varies": 2, "not_verified": 3}
SEARCH_KEYWORD_BONUS = 0.25


# ------------------------------------------------------------------ serializers
def _item(s: Scholarship, cls=ScholarshipListItem, relevance: float | None = None, **extra):
    return cls(
        **{f: getattr(s, f) for f in (
            "id", "slug", "name", "provider", "provider_type", "country", "university", "degree_levels", "fields",
            "program_type", "funding_type", "covers_tuition", "covers_stipend", "covers_accommodation", "covers_travel",
            "description", "min_cgpa", "min_percentage", "ielts_min", "max_age", "province_restriction", "opening_date",
            "deadline", "window_note", "official_url", "apply_url", "program_status", "application_status",
            "last_verified_at", "created_at")},
        official_link_valid=classify_link(s.apply_url or s.official_url, s.link_vouched_by)[0],
        relevance=relevance, **deadline_info(s.deadline, s.application_status), **extra,
    )


def _detail(s: Scholarship, cls=ScholarshipDetail, **extra):
    return cls(
        **_item(s).model_dump(),
        **{f: getattr(s, f) for f in (
            "benefits", "eligibility_criteria", "eligibility_rules", "language_requirements", "required_education",
            "nationality_restriction", "required_documents", "application_process", "program_end_date", "source_url",
            "link_vouched_by", "verification_notes", "updated_at")},
        official_link_reason=classify_link(s.official_url, s.link_vouched_by)[1], **extra,
    )


def _eligibility_out(s: Scholarship, result) -> EligibilityOut:
    return EligibilityOut(scholarship_id=s.id, overall=result.overall, matched=result.matched, unmatched=result.unmatched,
                          unknown=result.unknown, manual=result.manual, items=[i.__dict__ for i in result.items])


def _get(db: Session, id_or_slug: str, public: bool = True) -> Scholarship:
    stmt = select(Scholarship).where(
        Scholarship.id == int(id_or_slug) if id_or_slug.isdigit() else Scholarship.slug == id_or_slug)
    s = db.scalar(stmt)
    if not s or (public and not s.is_active):
        raise HTTPException(404, "Scholarship not found.")
    return s


# ------------------------------------------------------------------ public
@router.get("", response_model=ScholarshipsListResponse)
def list_scholarships(
    q: str | None = Query(None, max_length=200, description="Semantic search: field, topic, programme or provider"),
    country: str | None = None,
    university: str | None = None,
    degree: str | None = None,
    field: str | None = Query(None, max_length=120, description="Academic field (matched semantically)"),
    max_min_cgpa: float | None = Query(None, ge=0, le=4, description="Only scholarships whose minimum CGPA is at most this"),
    funding: str | None = None,
    provider: str | None = None,
    province: str | None = Query(None, description="Include programmes open to this province (or unrestricted)"),
    application_status: str | None = None,
    program_status: str | None = None,
    deadline_before: date | None = None,
    ielts: str | None = Query(None, pattern="^(required|not_required)$"),
    program_type: str | None = Query(None, pattern="^(coursework|research|both)$"),
    show_expired: bool = False,
    ids: str | None = Query(None, max_length=2000),
    sort: str = Query("relevance", pattern="^(relevance|funding|newest|deadline)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(Scholarship).where(Scholarship.is_active.is_(True))
    if ids:
        stmt = stmt.where(Scholarship.id.in_([int(x) for x in re.findall(r"\d+", ids)][:300] or [-1]))
    if country:
        stmt = stmt.where(Scholarship.country == country)
    if university:
        stmt = stmt.where(Scholarship.university == university)
    if funding:
        stmt = stmt.where(Scholarship.funding_type == funding)
    if provider:
        stmt = stmt.where(Scholarship.provider == provider)
    if application_status:
        stmt = stmt.where(Scholarship.application_status == application_status)
    if program_status:
        stmt = stmt.where(Scholarship.program_status == program_status)
    elif not show_expired and not ids:
        stmt = stmt.where(Scholarship.program_status != "Expired")
    if deadline_before:
        stmt = stmt.where(Scholarship.deadline.is_not(None), Scholarship.deadline <= deadline_before,
                          Scholarship.deadline >= date.today())
    if max_min_cgpa is not None:
        stmt = stmt.where(or_(Scholarship.min_cgpa.is_(None), Scholarship.min_cgpa <= max_min_cgpa))
    if ielts == "required":
        stmt = stmt.where(Scholarship.ielts_min.is_not(None))
    elif ielts == "not_required":
        stmt = stmt.where(Scholarship.ielts_min.is_(None))
    if program_type:
        stmt = stmt.where(Scholarship.program_type.in_([program_type, "both"]))
    rows = db.scalars(stmt).all()

    # JSON-list filters (small dataset; done in Python for DB portability)
    if degree:
        rows = [s for s in rows if degree in (s.degree_levels or [])]
    if province:
        rows = [s for s in rows if not s.province_restriction or province in s.province_restriction]

    relevance: dict[int, float] = {}
    method = None
    query_text = " ".join(x for x in (q, field) if x)
    if query_text.strip():
        embedder = get_embedder()
        method = embedder.name
        sims = similarities(db, embedder.embed_query(query_text), [s.id for s in rows])
        keyword = (q or field or "").strip().lower()
        field_sim = FieldSimilarity()
        kept = []
        for s in rows:
            field_score, _ = field_sim.best_field(field or q or "", s.fields)
            rel = combined_relevance(normalise_similarity(sims.get(s.id, 0.0), embedder), field_score)
            hay = f"{s.name} {s.provider} {s.country} {' '.join(s.fields or [])}".lower()
            if keyword and keyword in hay:
                rel = min(1.0, rel + SEARCH_KEYWORD_BONUS)
            # "All fields" scholarships stay visible for field filters (they accept any field)
            if field and (s.fields or ["All fields"])[0].startswith("All fields"):
                rel = max(rel, 0.35)
            if rel >= 0.3:
                relevance[s.id] = round(rel, 3)
                kept.append(s)
        rows = kept

    if sort == "deadline":
        rows.sort(key=lambda s: (s.deadline is None or s.deadline < date.today(), s.deadline or date.max, s.name))
    elif sort == "newest":
        rows.sort(key=lambda s: s.created_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    elif sort == "funding":
        rows.sort(key=lambda s: (FUNDING_ORDER.get(s.funding_type, 9), APP_ORDER.get(s.application_status, 9), s.name))
    else:
        rows.sort(key=lambda s: (-relevance.get(s.id, 0), s.program_status != "Active",
                                 APP_ORDER.get(s.application_status, 9), FUNDING_ORDER.get(s.funding_type, 9), s.name))

    total = len(rows)
    start = (page - 1) * page_size
    return ScholarshipsListResponse(
        items=[_item(s, relevance=relevance.get(s.id)) for s in rows[start:start + page_size]],
        total=total, page=page, page_size=page_size, total_pages=max(1, math.ceil(total / page_size)),
        search_method=method,
    )


@router.get("/filters", response_model=ScholarshipFilters)
def scholarship_filters(db: Session = Depends(get_db)):
    rows = db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True))).all()

    def count(values):
        out: dict[str, int] = {}
        for v in values:
            if v:
                out[v] = out.get(v, 0) + 1
        return [{"value": k, "count": v} for k, v in sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))]

    return ScholarshipFilters(
        countries=count(s.country for s in rows), providers=count(s.provider for s in rows),
        universities=count(s.university for s in rows),
        degree_levels=count(level for s in rows for level in s.degree_levels or []),
        funding_types=count(s.funding_type for s in rows),
        application_statuses=count(s.application_status for s in rows),
        program_statuses=count(s.program_status for s in rows),
    )


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)):
    rows = db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True),
                                                Scholarship.program_status != "Expired")).all()
    today = date.today()
    soon = [s for s in rows if s.deadline and today <= s.deadline <= today + timedelta(days=30)]
    upcoming_deadlines = sorted([s for s in rows if s.deadline and s.deadline >= today], key=lambda s: s.deadline)[:6]
    recent = sorted(rows, key=lambda s: s.created_at, reverse=True)[:6]
    return DashboardStats(
        total_verified=sum(1 for s in rows if s.last_verified_at), total_listed=len(rows),
        fully_funded=sum(1 for s in rows if s.funding_type == "fully_funded"),
        open_now=sum(1 for s in rows if s.application_status == "Open"),
        upcoming_windows=sum(1 for s in rows if s.application_status == "Upcoming"),
        deadlines_next_30_days=len(soon),
        recently_added=[_item(s) for s in recent], upcoming_deadlines=[_item(s) for s in upcoming_deadlines],
        last_verified_at=max((s.last_verified_at for s in rows if s.last_verified_at), default=None),
    )


@router.get("/calendar", response_model=list[ScholarshipListItem])
def deadline_calendar(start: date = Query(...), end: date = Query(...), db: Session = Depends(get_db)):
    """Scholarships with a verified deadline or opening date inside [start, end]."""
    if (end - start).days > 500 or end < start:
        raise HTTPException(422, "Invalid range (max ~16 months).")
    rows = db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True), or_(
        Scholarship.deadline.between(start, end), Scholarship.opening_date.between(start, end)))).all()
    return [_item(s) for s in sorted(rows, key=lambda s: s.deadline or s.opening_date)]


@router.post("/matches", response_model=MatchResponse)
def match_scholarships(req: MatchRequest, db: Session = Depends(get_db)):
    """Semantic + rule-based recommendations. The profile is processed in memory and never stored."""
    ranked, method, evaluated = recommend(db, req.profile.model_dump(), req.limit, req.include_not_eligible)
    return MatchResponse(
        items=[MatchItem(scholarship=_item(r["scholarship"]), eligibility=_eligibility_out(r["scholarship"], r["result"]),
                         relevance=r["relevance"], rank_score=r["rank_score"], reasons=r["reasons"]) for r in ranked],
        evaluated=evaluated, matching_method=f"{method} embeddings + pgvector cosine search + rule-based eligibility",
    )


@router.get("/{id_or_slug}", response_model=ScholarshipDetail)
def get_scholarship(id_or_slug: str, db: Session = Depends(get_db)):
    return _detail(_get(db, id_or_slug))


@router.post("/{id_or_slug}/eligibility", response_model=EligibilityOut)
def check_eligibility(id_or_slug: str, profile: StudentProfile, db: Session = Depends(get_db)):
    s = _get(db, id_or_slug)
    return _eligibility_out(s, evaluate_profile(s, profile.model_dump(), FieldSimilarity()))


# ------------------------------------------------------------------ admin
def _validate(data: dict):
    for key in ("official_url", "apply_url", "source_url"):
        if data.get(key):
            ok, reason = classify_link(data[key], data.get("link_vouched_by"))
            if not ok:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{key}: {reason}")
    if data.get("opening_date") and data.get("deadline") and data["deadline"] < data["opening_date"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "deadline cannot be before opening_date.")
    rules = data.get("eligibility_rules")
    if rules is not None:
        from app.services.scholarships.eligibility import RULE_KEYS
        unknown = set(rules) - RULE_KEYS
        if unknown:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown eligibility rule keys: {sorted(unknown)}")


def _slugify(name: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")[:150]


def _json(v):
    return v.isoformat() if hasattr(v, "isoformat") else v


def _apply_status_rules(s: Scholarship):
    r = compute_statuses(s.program_status, s.application_status, s.opening_date, s.deadline, s.program_end_date)
    s.program_status, s.application_status = r.program_status, r.application_status


def _admin_detail(db: Session, sid: str) -> AdminScholarshipDetail:
    s = _get(db, sid, public=False)
    logs = [ChangeLogOut.model_validate(log) for log in s.change_logs[:50]]
    return _detail(s, AdminScholarshipDetail, is_active=s.is_active, last_checked_at=s.last_checked_at,
                   last_http_status=s.last_http_status, change_logs=logs)


def _duplicate_of(db: Session, name: str, exclude_id: int | None = None) -> Scholarship | None:
    target = normalise_name(name)
    for s in db.scalars(select(Scholarship)).all():
        if s.id != exclude_id and difflib.SequenceMatcher(None, target, normalise_name(s.name)).ratio() >= 0.9:
            return s
    return None


@admin_router.get("/stats", response_model=AdminStats)
def admin_stats(db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.scalars(select(Scholarship)).all()
    today = date.today()

    def tally(attr):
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


@admin_router.get("", response_model=list[AdminScholarshipItem])
def admin_list(db: Session = Depends(get_db), _=Depends(require_admin)):
    open_counts = dict(db.execute(select(ScholarshipReviewItem.scholarship_id, func.count()).where(
        ScholarshipReviewItem.status == "open").group_by(ScholarshipReviewItem.scholarship_id)).all())
    rows = sorted(db.scalars(select(Scholarship)).all(), key=lambda s: (s.country, s.name))
    return [_item(s, AdminScholarshipItem, is_active=s.is_active, open_review_items=open_counts.get(s.id, 0),
                  last_checked_at=s.last_checked_at, last_http_status=s.last_http_status) for s in rows]


@admin_router.post("", response_model=AdminScholarshipDetail, status_code=201)
def admin_create(body: ScholarshipWrite, db: Session = Depends(get_db), _=Depends(require_admin)):
    data = body.model_dump()
    data["source_url"] = data.get("source_url") or data["official_url"]
    _validate(data)
    data["slug"] = data.get("slug") or _slugify(data["name"])
    dup = db.scalar(select(Scholarship).where(Scholarship.slug == data["slug"])) or _duplicate_of(db, data["name"])
    if dup:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Duplicate of existing scholarship '{dup.name}' (id {dup.id}).")
    s = Scholarship(**denormalise_rules(data))
    _apply_status_rules(s)
    db.add(s)
    db.flush()
    db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="admin", action="created", evidence_url=s.source_url))
    db.commit()
    refresh_embeddings(db)
    return _admin_detail(db, str(s.id))


@admin_router.get("/review-items", response_model=list[ReviewItemOut])
def admin_review_items(item_status: str = Query("open", alias="status"), db: Session = Depends(get_db),
                       _=Depends(require_admin)):
    stmt = select(ScholarshipReviewItem, Scholarship.name).outerjoin(
        Scholarship, Scholarship.id == ScholarshipReviewItem.scholarship_id)
    if item_status != "all":
        stmt = stmt.where(ScholarshipReviewItem.status == item_status)
    rank = {"high": 0, "medium": 1, "low": 2}
    items = [ReviewItemOut.model_validate(r).model_copy(update={"scholarship_name": n})
             for r, n in db.execute(stmt.order_by(ScholarshipReviewItem.id.desc()).limit(500)).all()]
    return sorted(items, key=lambda i: (rank.get(i.severity, 3), -i.id))


@admin_router.post("/review-items/{item_id}/resolve", response_model=ReviewItemOut)
def admin_resolve(item_id: int, body: ResolveRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    item = db.get(ScholarshipReviewItem, item_id)
    if not item:
        raise HTTPException(404, "Review item not found.")
    item.status, item.resolution_note, item.resolved_at = body.status, body.note, datetime.now(timezone.utc)
    if item.scholarship_id:
        db.add(ScholarshipChangeLog(scholarship_id=item.scholarship_id, actor="admin", action=f"review_{body.status}",
                                    note=f"[{item.kind}] {body.note or ''}".strip()))
    db.commit()
    return ReviewItemOut.model_validate(item)


@admin_router.get("/candidates", response_model=list[CandidateOut])
def admin_candidates(cand_status: str = Query("pending", alias="status"), source: str | None = None,
                     db: Session = Depends(get_db), _=Depends(require_admin)):
    stmt = select(ScholarshipCandidate)
    if cand_status != "all":
        stmt = stmt.where(ScholarshipCandidate.status == cand_status)
    if source:
        stmt = stmt.where(ScholarshipCandidate.source == source)
    return db.scalars(stmt.order_by(ScholarshipCandidate.id).limit(1000)).all()


@admin_router.post("/candidates/approve", response_model=list[CandidateOut])
def admin_approve_candidates(body: CandidateDecision, db: Session = Depends(get_db), _=Depends(require_admin)):
    """Publish candidates as 'Verification Pending' records (official link confirmed via the listing page)."""
    out = []
    for cand in db.scalars(select(ScholarshipCandidate).where(ScholarshipCandidate.id.in_(body.ids))).all():
        if cand.status != "pending":
            continue
        if cand.duplicate_of_id or _duplicate_of(db, cand.name):
            cand.status, cand.note = "rejected", "Duplicate of an existing scholarship."
            cand.decided_at = datetime.now(timezone.utc)
            out.append(cand)
            continue
        sug = cand.suggested or {}
        slug = _slugify(cand.name)
        if db.scalar(select(Scholarship.id).where(Scholarship.slug == slug)):
            slug = f"{slug[:140]}-{cand.id}"
        if not classify_link(cand.url, cand.source_url)[0]:
            cand.note = "Rejected: link is not official and not vouched for by an official source."
            cand.status, cand.decided_at = "rejected", datetime.now(timezone.utc)
            out.append(cand)
            continue
        s = Scholarship(
            slug=slug, name=cand.name, provider=sug.get("provider", "See official page"),
            provider_type=sug.get("provider_type", "government"), country=sug.get("country", "Multiple"),
            degree_levels=sug.get("degree_levels") or ["masters"], fields=["All fields"],
            funding_type=sug.get("funding_type", "not_verified"),
            description=f"{cand.name}. Discovered on {cand.source_url}. Details awaiting verification — see the official page.",
            official_url=cand.url, source_url=cand.source_url, link_vouched_by=cand.source_url,
            program_status="Verification Pending", application_status="Unknown",
            verification_notes=f"Approved from collector candidate #{cand.id}. {body.note or ''}".strip(),
        )
        db.add(s)
        db.flush()
        db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="admin", action="approved_candidate",
                                    evidence_url=cand.source_url, note=cand.evidence))
        cand.status, cand.scholarship_id, cand.decided_at = "approved", s.id, datetime.now(timezone.utc)
        out.append(cand)
    db.commit()
    refresh_embeddings(db)
    return out


@admin_router.post("/candidates/reject", response_model=list[CandidateOut])
def admin_reject_candidates(body: CandidateDecision, db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.scalars(select(ScholarshipCandidate).where(ScholarshipCandidate.id.in_(body.ids))).all()
    for c in rows:
        c.status, c.note, c.decided_at = "rejected", body.note or c.note, datetime.now(timezone.utc)
    db.commit()
    return rows


@admin_router.get("/duplicates", response_model=list[DuplicatePair])
def admin_duplicates(db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.scalars(select(Scholarship)).all()
    pairs = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            ratio = difflib.SequenceMatcher(None, normalise_name(a.name), normalise_name(b.name)).ratio()
            same_link = (a.apply_url or a.official_url).rstrip("/") == (b.apply_url or b.official_url).rstrip("/") \
                and a.official_url.count("/") > 3
            if ratio >= 0.85 or same_link:
                pairs.append(DuplicatePair(a=_item(a), b=_item(b), similarity=round(max(ratio, 1.0 if same_link else 0), 3)))
    return sorted(pairs, key=lambda p: -p.similarity)


@admin_router.post("/duplicates/merge")
def admin_merge(body: MergeRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    keep, remove = _get(db, str(body.keep_id), False), _get(db, str(body.remove_id), False)
    if keep.id == remove.id:
        raise HTTPException(422, "Choose two different records.")
    db.add(ScholarshipChangeLog(scholarship_id=keep.id, actor="admin", action="merged_duplicate",
                                note=f"Removed duplicate #{remove.id} '{remove.name}'."))
    db.delete(remove)
    db.commit()
    return {"message": f"Kept #{keep.id}; deleted duplicate #{body.remove_id}."}


@admin_router.get("/change-logs", response_model=list[ChangeLogOut])
def admin_change_logs(limit: int = Query(200, ge=1, le=500), db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.execute(select(ScholarshipChangeLog, Scholarship.name).join(Scholarship)
                      .order_by(ScholarshipChangeLog.id.desc()).limit(limit)).all()
    return [ChangeLogOut.model_validate(log).model_copy(update={"scholarship_name": n}) for log, n in rows]


@admin_router.get("/sync-logs", response_model=list[SyncLogOut])
def admin_sync_logs(db: Session = Depends(get_db), _=Depends(require_admin)):
    return db.scalars(select(ScholarshipSyncLog).order_by(ScholarshipSyncLog.id.desc()).limit(50)).all()


_manual_run: asyncio.Task | None = None


async def _run_collector():
    db = SessionLocal()
    try:
        await ScholarshipCollector(db).run(trigger="manual")
        await asyncio.to_thread(_embed_in_new_session)
    finally:
        db.close()


def _embed_in_new_session():
    db = SessionLocal()
    try:
        refresh_embeddings(db)
    finally:
        db.close()


@admin_router.post("/sync", status_code=202)
async def admin_sync(_=Depends(require_admin)):
    global _manual_run
    if RUN_LOCK.locked() or (_manual_run and not _manual_run.done()):
        raise HTTPException(status.HTTP_409_CONFLICT, "A data update is already running.")
    _manual_run = asyncio.create_task(_run_collector())
    return {"message": "Data update started. Check sync logs for progress."}


@admin_router.post("/expire-closed")
def admin_apply_date_rules(db: Session = Depends(get_db), _=Depends(require_admin)):
    """Apply date rules now (close passed windows, open started windows, expire ended programmes)."""
    return {"updated": ScholarshipCollector(db).apply_date_rules()}


@admin_router.get("/{sid}", response_model=AdminScholarshipDetail)
def admin_get(sid: str, db: Session = Depends(get_db), _=Depends(require_admin)):
    return _admin_detail(db, sid)


@admin_router.put("/{sid}", response_model=AdminScholarshipDetail)
def admin_update(sid: int, body: ScholarshipUpdate, db: Session = Depends(get_db), _=Depends(require_admin)):
    s = _get(db, str(sid), False)
    data = body.model_dump(exclude_unset=True)
    merged = {**{k: getattr(s, k) for k in ("opening_date", "deadline", "link_vouched_by")}, **data}
    _validate(merged)
    if "name" in data and data["name"].lower() != s.name.lower():
        dup = _duplicate_of(db, data["name"], exclude_id=s.id)
        if dup:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Another scholarship is already named '{dup.name}'.")
    if "eligibility_rules" in data:
        data = denormalise_rules(data)
    changes = {}
    for key, value in data.items():
        if key == "slug" and not value:
            continue
        old = getattr(s, key)
        if old != value:
            changes[key] = [_json(old), _json(value)]
            setattr(s, key, value)
    if changes:
        _apply_status_rules(s)
        db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="admin", action="updated", changes=changes,
                                    evidence_url=s.source_url))
        db.commit()
        refresh_embeddings(db)
    return _admin_detail(db, str(s.id))


@admin_router.delete("/{sid}")
def admin_delete(sid: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    s = _get(db, str(sid), False)
    db.delete(s)
    db.commit()
    return {"message": f"Deleted scholarship #{sid}."}


@admin_router.post("/{sid}/verify", response_model=AdminScholarshipDetail)
def admin_verify(sid: int, body: VerifyRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    s = _get(db, str(sid), False)
    new_status = body.program_status or ("Active" if s.program_status == "Verification Pending" else s.program_status)
    changes = {"program_status": [s.program_status, new_status]} if new_status != s.program_status else None
    s.program_status = new_status
    s.last_verified_at = datetime.now(timezone.utc)
    if body.note:
        s.verification_notes = body.note
    db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="admin", action="verified", changes=changes, note=body.note,
                                evidence_url=s.source_url))
    db.commit()
    return _admin_detail(db, str(s.id))


@admin_router.post("/{sid}/{action}", response_model=AdminScholarshipDetail)
def admin_toggle(sid: int, action: str, db: Session = Depends(get_db), _=Depends(require_admin)):
    if action not in ("activate", "deactivate", "expire"):
        raise HTTPException(404, "Unknown action.")
    s = _get(db, str(sid), False)
    if action == "expire":
        changes = {"program_status": [s.program_status, "Expired"], "application_status": [s.application_status, "Closed"]}
        s.program_status, s.application_status = "Expired", "Closed"
    else:
        active = action == "activate"
        changes = {"is_active": [s.is_active, active]}
        s.is_active = active
    db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="admin", action=action, changes=changes))
    db.commit()
    return _admin_detail(db, str(s.id))


__all__ = ["router", "admin_router", "FUNDING_TYPES"]
