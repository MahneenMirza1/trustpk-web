"""Public and admin API for the Government Schemes module."""

import asyncio
import logging
import math
import re
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.data.pk_locations import REGIONS, district_for_city, get_locations
from app.db.database import SessionLocal, get_db
from app.models.government_scheme import GovernmentScheme, SchemeChangeLog, SchemeReviewItem, SchemeSyncLog
from app.schemas.government_scheme import (
    CATEGORIES,
    AdminSchemeDetail,
    AdminSchemeItem,
    AdminStats,
    ChangeLogOut,
    EligibilityOut,
    RecommendationItem,
    RecommendationRequest,
    RecommendationResponse,
    ResolveRequest,
    ReviewItemOut,
    SchemeDetail,
    SchemeFiltersResponse,
    SchemeListItem,
    SchemeProfile,
    SchemesListResponse,
    SchemeUpdate,
    SchemeWrite,
    SyncLogOut,
    VerifyRequest,
)
from app.services.schemes.eligibility import evaluate, rank_score
from app.services.schemes.monitor import RUN_LOCK, SchemeMonitor
from app.services.schemes.status import deadline_info
from app.services.schemes.url_validation import classify_url

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/schemes", tags=["Government Schemes"])
admin_router = APIRouter(prefix="/api/admin/schemes", tags=["Government Schemes Admin"])

STATUS_ORDER = {"Active": 0, "Verification Pending": 1, "Suspended": 2, "Expired": 3}
APPLICATION_ORDER = {"Open": 0, "Rolling": 1, "Unknown": 2, "Closed": 3}


# ------------------------------------------------------------------ serializers
def _list_item(s: GovernmentScheme, cls=SchemeListItem, **extra):
    valid, _ = classify_url(s.official_url)
    return cls(
        id=s.id, slug=s.slug, name=s.name, region=s.region, districts=s.districts, category=s.category,
        department=s.department, short_description=s.short_description, official_url=s.official_url,
        apply_url=s.apply_url, program_status=s.program_status, application_status=s.application_status,
        opening_date=s.opening_date, closing_date=s.closing_date, expiry_date=s.expiry_date,
        last_verified_at=s.last_verified_at, is_demo=s.is_demo, official_link_valid=valid,
        **deadline_info(s.closing_date, s.application_status), **extra,
    )


def _detail(s: GovernmentScheme, cls=SchemeDetail, **extra):
    base = _list_item(s).model_dump()
    return cls(
        **base, description=s.description, benefits=s.benefits, eligibility_criteria=s.eligibility_criteria,
        eligibility_rules=s.eligibility_rules, required_documents=s.required_documents,
        application_process=s.application_process, helpline=s.helpline, verification_notes=s.verification_notes,
        official_link_reason=classify_url(s.official_url)[1], updated_at=s.updated_at, **extra,
    )


def _eligibility(s: GovernmentScheme, profile: SchemeProfile):
    data = profile.model_dump()
    if not data.get("district") and data.get("city") and data.get("region"):
        data["district"] = district_for_city(data["region"], data["city"])
    result = evaluate(s.region, s.districts, s.eligibility_rules, data)
    out = EligibilityOut(scheme_id=s.id, overall=result.overall, matched=result.matched, unmatched=result.unmatched,
                         unknown=result.unknown, manual=result.manual, score=result.score,
                         items=[i.__dict__ for i in result.items])
    return result, out


def _get_scheme(db: Session, id_or_slug: str, public: bool = True) -> GovernmentScheme:
    stmt = select(GovernmentScheme)
    stmt = stmt.where(GovernmentScheme.id == int(id_or_slug)) if id_or_slug.isdigit() else stmt.where(
        GovernmentScheme.slug == id_or_slug)
    scheme = db.scalar(stmt)
    if not scheme or (public and not scheme.is_active):
        raise HTTPException(status_code=404, detail="Scheme not found.")
    return scheme


def _matches_district(s: GovernmentScheme, district: str | None) -> bool:
    if not district or not s.districts:
        return True
    return district.lower() in {d.lower() for d in s.districts}


def _sort_key(sort: str):
    if sort == "deadline":
        return lambda s: (s.closing_date is None, s.closing_date or datetime.max.date(), s.name)
    if sort == "name":
        return lambda s: s.name.lower()
    if sort == "recent":
        return lambda s: (s.last_verified_at is None, -(s.last_verified_at.timestamp() if s.last_verified_at else 0))
    return lambda s: (STATUS_ORDER.get(s.program_status, 9), APPLICATION_ORDER.get(s.application_status, 9),
                      s.closing_date is None, s.closing_date or datetime.max.date(), s.name.lower())


# ------------------------------------------------------------------ public
@router.get("", response_model=SchemesListResponse)
def list_schemes(
    q: str | None = Query(None, max_length=100, description="Search name, description, department, category"),
    region: str | None = Query(None, description="Region; federal schemes are included unless include_federal=false"),
    district: str | None = Query(None, max_length=100),
    city: str | None = Query(None, max_length=100),
    include_federal: bool = True,
    category: str | None = None,
    program_status: str | None = None,
    application_status: str | None = None,
    show_expired: bool = False,
    ids: str | None = Query(None, max_length=1000, description="Comma-separated scheme IDs (bookmarks)"),
    sort: str = Query("relevance", pattern="^(relevance|deadline|name|recent)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(GovernmentScheme).where(GovernmentScheme.is_active.is_(True))

    if ids:
        id_list = [int(x) for x in re.findall(r"\d+", ids)][:200]
        stmt = stmt.where(GovernmentScheme.id.in_(id_list or [-1]))
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(GovernmentScheme.name.ilike(like), GovernmentScheme.short_description.ilike(like),
                              GovernmentScheme.description.ilike(like), GovernmentScheme.department.ilike(like),
                              GovernmentScheme.category.ilike(like)))
    if region and region != "All":
        if region == "Federal" or not include_federal:
            stmt = stmt.where(GovernmentScheme.region == region)
        else:
            stmt = stmt.where(GovernmentScheme.region.in_([region, "Federal"]))
    if category:
        stmt = stmt.where(GovernmentScheme.category == category)
    if program_status:
        stmt = stmt.where(GovernmentScheme.program_status == program_status)
    elif not show_expired and not ids:
        stmt = stmt.where(GovernmentScheme.program_status != "Expired")
    if application_status:
        stmt = stmt.where(GovernmentScheme.application_status == application_status)

    if not district and city and region:
        district = district_for_city(region, city)

    # Dataset is small (hundreds of rows); district matching on the JSON list is done in Python.
    rows = [s for s in db.scalars(stmt).all() if _matches_district(s, district)]
    rows.sort(key=_sort_key(sort))
    total = len(rows)
    start = (page - 1) * page_size
    return SchemesListResponse(
        items=[_list_item(s) for s in rows[start:start + page_size]],
        total=total, page=page, page_size=page_size, total_pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/filters", response_model=SchemeFiltersResponse)
def scheme_filters(db: Session = Depends(get_db)):
    active = GovernmentScheme.is_active.is_(True)

    def counts(column):
        return dict(db.execute(select(column, func.count()).where(active).group_by(column)).all())

    regions, categories = counts(GovernmentScheme.region), counts(GovernmentScheme.category)
    programs, applications = counts(GovernmentScheme.program_status), counts(GovernmentScheme.application_status)
    return SchemeFiltersResponse(
        regions=[{"value": r, "count": regions.get(r, 0)} for r in REGIONS],
        categories=[{"value": c, "count": categories.get(c, 0)} for c in CATEGORIES],
        program_statuses=[{"value": s, "count": programs.get(s, 0)} for s in STATUS_ORDER],
        application_statuses=[{"value": s, "count": applications.get(s, 0)} for s in APPLICATION_ORDER],
        total_active=programs.get("Active", 0),
        last_verified_at=db.scalar(select(func.max(GovernmentScheme.last_verified_at)).where(active)),
    )


@router.get("/locations")
def scheme_locations():
    """Region -> district -> city reference data for dependent filters."""
    return {"regions": REGIONS, "locations": get_locations()}


@router.post("/recommendations", response_model=RecommendationResponse)
def recommend_schemes(req: RecommendationRequest, db: Session = Depends(get_db)):
    """Rank schemes for a citizen profile with the transparent rule engine. The profile is not stored."""
    schemes = db.scalars(select(GovernmentScheme).where(
        GovernmentScheme.is_active.is_(True), GovernmentScheme.program_status.in_(["Active", "Verification Pending"]),
    )).all()
    ranked = []
    for s in schemes:
        result, out = _eligibility(s, req.profile)
        if result.overall == "Not Eligible" and not req.include_not_eligible:
            continue
        item = _list_item(s)
        ranked.append(RecommendationItem(
            scheme=item, eligibility=out,
            rank_score=rank_score(result, s.application_status, s.program_status, item.days_remaining),
        ))
    ranked.sort(key=lambda r: (-r.rank_score, r.scheme.name))
    return RecommendationResponse(items=ranked[:req.limit], evaluated=len(schemes),
                                  ranking_method="rule-based (published criteria match + application window + verification)")


@router.get("/{id_or_slug}", response_model=SchemeDetail)
def get_scheme(id_or_slug: str, db: Session = Depends(get_db)):
    return _detail(_get_scheme(db, id_or_slug))


@router.post("/{id_or_slug}/eligibility", response_model=EligibilityOut)
def check_scheme_eligibility(id_or_slug: str, profile: SchemeProfile, db: Session = Depends(get_db)):
    return _eligibility(_get_scheme(db, id_or_slug), profile)[1]


# ------------------------------------------------------------------ admin
def require_admin(x_admin_token: str | None = Header(None)) -> str:
    expected = get_settings().admin_api_token
    if not expected:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Admin API disabled. Set ADMIN_API_TOKEN on the backend.")
    if not x_admin_token or not secrets.compare_digest(x_admin_token, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid admin token.")
    return "admin"


def _validate_links(data: dict) -> None:
    for key in ("official_url", "apply_url"):
        url = data.get(key)
        if url:
            ok, reason = classify_url(url)
            if not ok:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{key}: {reason}")
    if data.get("opening_date") and data.get("closing_date") and data["closing_date"] < data["opening_date"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "closing_date cannot be before opening_date.")


def _slugify(name: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")[:150]


def _jsonable(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


@admin_router.get("/stats", response_model=AdminStats)
def admin_stats(db: Session = Depends(get_db), _=Depends(require_admin)):
    total = db.scalar(select(func.count()).select_from(GovernmentScheme)) or 0
    active = db.scalar(select(func.count()).where(GovernmentScheme.is_active.is_(True))) or 0
    by_status = dict(db.execute(select(GovernmentScheme.program_status, func.count()).group_by(GovernmentScheme.program_status)).all())
    open_items = db.scalar(select(func.count()).where(SchemeReviewItem.status == "open")) or 0
    high = db.scalar(select(func.count()).where(SchemeReviewItem.status == "open", SchemeReviewItem.severity == "high")) or 0
    last = db.scalar(select(SchemeSyncLog).order_by(SchemeSyncLog.id.desc()).limit(1))
    return AdminStats(total=total, active=active, inactive=total - active, by_program_status=by_status,
                      open_review_items=open_items, high_severity_review_items=high,
                      last_sync=SyncLogOut.model_validate(last) if last else None)


@admin_router.get("", response_model=list[AdminSchemeItem])
def admin_list(q: str | None = None, program_status: str | None = None, include_inactive: bool = True,
               db: Session = Depends(get_db), _=Depends(require_admin)):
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
    return [_list_item(s, AdminSchemeItem, is_active=s.is_active, open_review_items=open_counts.get(s.id, 0),
                       last_checked_at=s.last_checked_at, last_http_status=s.last_http_status) for s in rows]


@admin_router.post("", response_model=AdminSchemeDetail, status_code=201)
def admin_create(body: SchemeWrite, db: Session = Depends(get_db), _=Depends(require_admin)):
    data = body.model_dump()
    _validate_links(data)
    data["slug"] = data.get("slug") or _slugify(data["name"])
    duplicate = db.scalar(select(GovernmentScheme).where(or_(
        GovernmentScheme.slug == data["slug"], func.lower(GovernmentScheme.name) == data["name"].lower())))
    if duplicate:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Duplicate of existing scheme '{duplicate.name}' (id {duplicate.id}).")
    scheme = GovernmentScheme(**data)
    db.add(scheme)
    db.flush()
    db.add(SchemeChangeLog(scheme_id=scheme.id, actor="admin", action="created", note="Created by administrator."))
    db.commit()
    db.refresh(scheme)
    return _admin_detail(db, str(scheme.id))


@admin_router.get("/review-items", response_model=list[ReviewItemOut])
def admin_review_items(item_status: str = Query("open", alias="status"), kind: str | None = None,
                       db: Session = Depends(get_db), _=Depends(require_admin)):
    stmt = select(SchemeReviewItem, GovernmentScheme.name).outerjoin(
        GovernmentScheme, GovernmentScheme.id == SchemeReviewItem.scheme_id)
    if item_status != "all":
        stmt = stmt.where(SchemeReviewItem.status == item_status)
    if kind:
        stmt = stmt.where(SchemeReviewItem.kind == kind)
    severity_rank = {"high": 0, "medium": 1, "low": 2}
    rows = db.execute(stmt.order_by(SchemeReviewItem.id.desc()).limit(500)).all()
    items = [ReviewItemOut.model_validate(r).model_copy(update={"scheme_name": name}) for r, name in rows]
    return sorted(items, key=lambda i: (severity_rank.get(i.severity, 3), -i.id))


@admin_router.post("/review-items/{item_id}/resolve", response_model=ReviewItemOut)
def admin_resolve_item(item_id: int, body: ResolveRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    item = db.get(SchemeReviewItem, item_id)
    if not item:
        raise HTTPException(404, "Review item not found.")
    item.status = body.status
    item.resolution_note = body.note
    item.resolved_at = datetime.now(timezone.utc)
    if item.scheme_id:
        db.add(SchemeChangeLog(scheme_id=item.scheme_id, actor="admin", action=f"review_{body.status}",
                               note=f"[{item.kind}] {body.note or ''}".strip()))
    db.commit()
    return ReviewItemOut.model_validate(item)


@admin_router.get("/change-logs", response_model=list[ChangeLogOut])
def admin_change_logs(scheme_id: int | None = None, limit: int = Query(100, ge=1, le=500),
                      db: Session = Depends(get_db), _=Depends(require_admin)):
    stmt = select(SchemeChangeLog, GovernmentScheme.name).join(GovernmentScheme)
    if scheme_id:
        stmt = stmt.where(SchemeChangeLog.scheme_id == scheme_id)
    rows = db.execute(stmt.order_by(SchemeChangeLog.id.desc()).limit(limit)).all()
    return [ChangeLogOut.model_validate(log).model_copy(update={"scheme_name": name}) for log, name in rows]


@admin_router.get("/sync-logs", response_model=list[SyncLogOut])
def admin_sync_logs(db: Session = Depends(get_db), _=Depends(require_admin)):
    return db.scalars(select(SchemeSyncLog).order_by(SchemeSyncLog.id.desc()).limit(50)).all()


_manual_run: asyncio.Task | None = None


async def _run_monitor_in_background():
    db = SessionLocal()
    try:
        await SchemeMonitor(db).run(trigger="manual")
    finally:
        db.close()


@admin_router.post("/sync", status_code=202)
async def admin_trigger_sync(_=Depends(require_admin)):
    """Start a verification run now. Poll /sync-logs for the result."""
    global _manual_run
    if RUN_LOCK.locked() or (_manual_run and not _manual_run.done()):
        raise HTTPException(status.HTTP_409_CONFLICT, "A verification run is already in progress.")
    _manual_run = asyncio.create_task(_run_monitor_in_background())
    return {"message": "Verification run started. Check sync logs for progress."}


def _admin_detail(db: Session, scheme_id: str) -> AdminSchemeDetail:
    scheme = _get_scheme(db, scheme_id, public=False)
    logs = [ChangeLogOut.model_validate(log) for log in scheme.change_logs[:50]]
    return _detail(scheme, AdminSchemeDetail, is_active=scheme.is_active, last_checked_at=scheme.last_checked_at,
                   last_http_status=scheme.last_http_status, change_logs=logs)


@admin_router.get("/{scheme_id}", response_model=AdminSchemeDetail)
def admin_get(scheme_id: str, db: Session = Depends(get_db), _=Depends(require_admin)):
    return _admin_detail(db, scheme_id)


@admin_router.put("/{scheme_id}", response_model=AdminSchemeDetail)
def admin_update(scheme_id: int, body: SchemeUpdate, db: Session = Depends(get_db), _=Depends(require_admin)):
    scheme = _get_scheme(db, str(scheme_id), public=False)
    data = body.model_dump(exclude_unset=True)
    merged = {"opening_date": scheme.opening_date, "closing_date": scheme.closing_date, **data}
    _validate_links(merged)
    if "name" in data and data["name"].lower() != scheme.name.lower():
        clash = db.scalar(select(GovernmentScheme).where(func.lower(GovernmentScheme.name) == data["name"].lower(),
                                                         GovernmentScheme.id != scheme.id))
        if clash:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Another scheme is already named '{clash.name}'.")
    changes = {}
    for key, value in data.items():
        if key == "slug" and not value:
            continue
        old = getattr(scheme, key)
        if old != value:
            changes[key] = [_jsonable(old), _jsonable(value)]
            setattr(scheme, key, value)
    if changes:
        db.add(SchemeChangeLog(scheme_id=scheme.id, actor="admin", action="updated", changes=changes))
        db.commit()
    return _admin_detail(db, str(scheme.id))


@admin_router.post("/{scheme_id}/verify", response_model=AdminSchemeDetail)
def admin_verify(scheme_id: int, body: VerifyRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    scheme = _get_scheme(db, str(scheme_id), public=False)
    new_status = body.program_status or ("Active" if scheme.program_status == "Verification Pending" else scheme.program_status)
    changes = {}
    if new_status != scheme.program_status:
        changes["program_status"] = [scheme.program_status, new_status]
        scheme.program_status = new_status
    scheme.last_verified_at = datetime.now(timezone.utc)
    if body.note:
        scheme.verification_notes = body.note
    db.add(SchemeChangeLog(scheme_id=scheme.id, actor="admin", action="verified", changes=changes or None, note=body.note))
    db.commit()
    return _admin_detail(db, str(scheme.id))


@admin_router.post("/{scheme_id}/deactivate", response_model=AdminSchemeDetail)
def admin_deactivate(scheme_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    return _set_active(db, scheme_id, False)


@admin_router.post("/{scheme_id}/activate", response_model=AdminSchemeDetail)
def admin_activate(scheme_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    return _set_active(db, scheme_id, True)


def _set_active(db: Session, scheme_id: int, active: bool):
    scheme = _get_scheme(db, str(scheme_id), public=False)
    if scheme.is_active != active:
        scheme.is_active = active
        db.add(SchemeChangeLog(scheme_id=scheme.id, actor="admin", action="activated" if active else "deactivated",
                               changes={"is_active": [not active, active]}))
        db.commit()
    return _admin_detail(db, str(scheme.id))
