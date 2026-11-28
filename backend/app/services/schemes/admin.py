"""Admin side of the Schemes module: CRUD with change logs, verification, review queue and manual runs."""

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.government_scheme import GovernmentScheme, SchemeChangeLog, SchemeReviewItem, SchemeSyncLog
from app.schemas.government_scheme import (
    AdminSchemeDetail,
    AdminSchemeItem,
    AdminStats,
    ChangeLogOut,
    ReviewItemOut,
    SyncLogOut,
)
from app.services.common import ManualRun, apply_changes, slugify
from app.services.schemes.catalog import get_scheme, to_detail, to_list_item
from app.services.schemes.monitor import RUN_LOCK, SchemeMonitor
from app.services.schemes.url_validation import classify_url

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}


def _validate(data: dict) -> None:
    """Links must be official (allowlisted government domains); dates must be in order."""
    for key in ("official_url", "apply_url"):
        if data.get(key):
            ok, reason = classify_url(data[key])
            if not ok:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{key}: {reason}")
    if data.get("opening_date") and data.get("closing_date") and data["closing_date"] < data["opening_date"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "closing_date cannot be before opening_date.")


def _log(db: Session, scheme_id: int, action: str, **fields) -> None:
    db.add(SchemeChangeLog(scheme_id=scheme_id, actor="admin", action=action, **fields))


def detail(db: Session, scheme_id: str) -> AdminSchemeDetail:
    s = get_scheme(db, scheme_id, public=False)
    return to_detail(s, AdminSchemeDetail, is_active=s.is_active, last_checked_at=s.last_checked_at,
                     last_http_status=s.last_http_status,
                     change_logs=[ChangeLogOut.model_validate(log) for log in s.change_logs[:50]])


def stats(db: Session) -> AdminStats:
    total = db.scalar(select(func.count()).select_from(GovernmentScheme)) or 0
    active = db.scalar(select(func.count()).where(GovernmentScheme.is_active.is_(True))) or 0
    by_status = dict(db.execute(select(GovernmentScheme.program_status, func.count())
                                .group_by(GovernmentScheme.program_status)).all())
    open_items = db.scalar(select(func.count()).where(SchemeReviewItem.status == "open")) or 0
    high = db.scalar(select(func.count()).where(SchemeReviewItem.status == "open",
                                                SchemeReviewItem.severity == "high")) or 0
    last = db.scalar(select(SchemeSyncLog).order_by(SchemeSyncLog.id.desc()).limit(1))
    return AdminStats(total=total, active=active, inactive=total - active, by_program_status=by_status,
                      open_review_items=open_items, high_severity_review_items=high,
                      last_sync=SyncLogOut.model_validate(last) if last else None)


def list_schemes(db: Session, q: str | None, program_status: str | None, include_inactive: bool) -> list[AdminSchemeItem]:
    stmt = select(GovernmentScheme)
    if not include_inactive:
        stmt = stmt.where(GovernmentScheme.is_active.is_(True))
    if q:
        stmt = stmt.where(or_(GovernmentScheme.name.ilike(f"%{q}%"), GovernmentScheme.department.ilike(f"%{q}%")))
    if program_status:
        stmt = stmt.where(GovernmentScheme.program_status == program_status)
    open_counts = dict(db.execute(select(SchemeReviewItem.scheme_id, func.count()).where(
        SchemeReviewItem.status == "open").group_by(SchemeReviewItem.scheme_id)).all())
    rows = sorted(db.scalars(stmt).all(), key=lambda s: (s.region, s.name))
    return [to_list_item(s, AdminSchemeItem, is_active=s.is_active, open_review_items=open_counts.get(s.id, 0),
                         last_checked_at=s.last_checked_at, last_http_status=s.last_http_status) for s in rows]


def create(db: Session, data: dict) -> AdminSchemeDetail:
    _validate(data)
    data["slug"] = data.get("slug") or slugify(data["name"])
    duplicate = db.scalar(select(GovernmentScheme).where(or_(
        GovernmentScheme.slug == data["slug"], func.lower(GovernmentScheme.name) == data["name"].lower())))
    if duplicate:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Duplicate of existing scheme '{duplicate.name}' (id {duplicate.id}).")
    scheme = GovernmentScheme(**data)
    db.add(scheme)
    db.flush()
    _log(db, scheme.id, "created", note="Created by administrator.")
    db.commit()
    return detail(db, str(scheme.id))


def update(db: Session, scheme_id: int, data: dict) -> AdminSchemeDetail:
    scheme = get_scheme(db, str(scheme_id), public=False)
    _validate({"opening_date": scheme.opening_date, "closing_date": scheme.closing_date, **data})
    if "name" in data and data["name"].lower() != scheme.name.lower():
        clash = db.scalar(select(GovernmentScheme).where(func.lower(GovernmentScheme.name) == data["name"].lower(),
                                                         GovernmentScheme.id != scheme.id))
        if clash:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Another scheme is already named '{clash.name}'.")
    changes = apply_changes(scheme, data)
    if changes:
        _log(db, scheme.id, "updated", changes=changes)
        db.commit()
    return detail(db, str(scheme.id))


def verify(db: Session, scheme_id: int, program_status: str | None, note: str | None) -> AdminSchemeDetail:
    """Record that an administrator checked the scheme against its official source."""
    scheme = get_scheme(db, str(scheme_id), public=False)
    new_status = program_status or ("Active" if scheme.program_status == "Verification Pending" else scheme.program_status)
    changes = {}
    if new_status != scheme.program_status:
        changes["program_status"] = [scheme.program_status, new_status]
        scheme.program_status = new_status
    scheme.last_verified_at = datetime.now(timezone.utc)
    if note:
        scheme.verification_notes = note
    _log(db, scheme.id, "verified", changes=changes or None, note=note)
    db.commit()
    return detail(db, str(scheme.id))


def set_active(db: Session, scheme_id: int, active: bool) -> AdminSchemeDetail:
    scheme = get_scheme(db, str(scheme_id), public=False)
    if scheme.is_active != active:
        scheme.is_active = active
        _log(db, scheme.id, "activated" if active else "deactivated", changes={"is_active": [not active, active]})
        db.commit()
    return detail(db, str(scheme.id))


# ------------------------------------------------------------------ review queue and logs
def review_items(db: Session, item_status: str, kind: str | None) -> list[ReviewItemOut]:
    stmt = select(SchemeReviewItem, GovernmentScheme.name).outerjoin(
        GovernmentScheme, GovernmentScheme.id == SchemeReviewItem.scheme_id)
    if item_status != "all":
        stmt = stmt.where(SchemeReviewItem.status == item_status)
    if kind:
        stmt = stmt.where(SchemeReviewItem.kind == kind)
    rows = db.execute(stmt.order_by(SchemeReviewItem.id.desc()).limit(500)).all()
    items = [ReviewItemOut.model_validate(r).model_copy(update={"scheme_name": name}) for r, name in rows]
    return sorted(items, key=lambda i: (SEVERITY_RANK.get(i.severity, 3), -i.id))


def resolve_review_item(db: Session, item_id: int, new_status: str, note: str | None) -> ReviewItemOut:
    item = db.get(SchemeReviewItem, item_id)
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Review item not found.")
    item.status, item.resolution_note, item.resolved_at = new_status, note, datetime.now(timezone.utc)
    if item.scheme_id:
        _log(db, item.scheme_id, f"review_{new_status}", note=f"[{item.kind}] {note or ''}".strip())
    db.commit()
    return ReviewItemOut.model_validate(item)


def change_logs(db: Session, scheme_id: int | None, limit: int) -> list[ChangeLogOut]:
    stmt = select(SchemeChangeLog, GovernmentScheme.name).join(GovernmentScheme)
    if scheme_id:
        stmt = stmt.where(SchemeChangeLog.scheme_id == scheme_id)
    rows = db.execute(stmt.order_by(SchemeChangeLog.id.desc()).limit(limit)).all()
    return [ChangeLogOut.model_validate(log).model_copy(update={"scheme_name": name}) for log, name in rows]


def sync_logs(db: Session) -> list[SchemeSyncLog]:
    return list(db.scalars(select(SchemeSyncLog).order_by(SchemeSyncLog.id.desc()).limit(50)).all())


# ------------------------------------------------------------------ manual verification run
manual_run = ManualRun(RUN_LOCK)


async def _run_monitor() -> None:
    db = SessionLocal()
    try:
        await SchemeMonitor(db).run(trigger="manual")
    finally:
        db.close()


def start_verification_run() -> bool:
    """Start a verification run in the background; False if one is already running."""
    return manual_run.start(_run_monitor)
