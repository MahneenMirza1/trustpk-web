"""Public read side of the Schemes module: lookup, search, filters, eligibility and recommendations."""

from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.data.pk_locations import REGIONS, district_for_city
from app.models.government_scheme import GovernmentScheme
from app.schemas.government_scheme import (
    CATEGORIES,
    EligibilityOut,
    RecommendationItem,
    RecommendationResponse,
    SchemeDetail,
    SchemeFiltersResponse,
    SchemeListItem,
    SchemeProfile,
    SchemesListResponse,
)
from app.services.common import paginate, parse_ids
from app.services.schemes.eligibility import EligibilityResult, evaluate, rank_score
from app.services.schemes.status import deadline_info
from app.services.schemes.url_validation import classify_url

STATUS_ORDER = {"Active": 0, "Verification Pending": 1, "Suspended": 2, "Expired": 3}
APPLICATION_ORDER = {"Open": 0, "Rolling": 1, "Unknown": 2, "Closed": 3}


# ------------------------------------------------------------------ serializers
def to_list_item(s: GovernmentScheme, cls=SchemeListItem, **extra):
    return cls(
        id=s.id, slug=s.slug, name=s.name, region=s.region, districts=s.districts, category=s.category,
        department=s.department, short_description=s.short_description, official_url=s.official_url,
        apply_url=s.apply_url, program_status=s.program_status, application_status=s.application_status,
        opening_date=s.opening_date, closing_date=s.closing_date, expiry_date=s.expiry_date,
        last_verified_at=s.last_verified_at, is_demo=s.is_demo, official_link_valid=classify_url(s.official_url)[0],
        **deadline_info(s.closing_date, s.application_status), **extra,
    )


def to_detail(s: GovernmentScheme, cls=SchemeDetail, **extra):
    return cls(
        **to_list_item(s).model_dump(), description=s.description, benefits=s.benefits,
        eligibility_criteria=s.eligibility_criteria, eligibility_rules=s.eligibility_rules,
        required_documents=s.required_documents, application_process=s.application_process, helpline=s.helpline,
        verification_notes=s.verification_notes, official_link_reason=classify_url(s.official_url)[1],
        updated_at=s.updated_at, **extra,
    )


# ------------------------------------------------------------------ queries
def get_scheme(db: Session, id_or_slug: str, public: bool = True) -> GovernmentScheme:
    """By numeric id or slug. Inactive schemes are hidden from the public API."""
    match = GovernmentScheme.id == int(id_or_slug) if id_or_slug.isdigit() else GovernmentScheme.slug == id_or_slug
    scheme = db.scalar(select(GovernmentScheme).where(match))
    if not scheme or (public and not scheme.is_active):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scheme not found.")
    return scheme


def _matches_district(s: GovernmentScheme, district: str | None) -> bool:
    if not district or not s.districts:
        return True
    return district.lower() in {d.lower() for d in s.districts}


def _sort_key(sort: str):
    if sort == "deadline":
        return lambda s: (s.closing_date is None, s.closing_date or date.max, s.name)
    if sort == "name":
        return lambda s: s.name.lower()
    if sort == "recent":
        return lambda s: (s.last_verified_at is None, -(s.last_verified_at.timestamp() if s.last_verified_at else 0))
    return lambda s: (STATUS_ORDER.get(s.program_status, 9), APPLICATION_ORDER.get(s.application_status, 9),
                      s.closing_date is None, s.closing_date or date.max, s.name.lower())


def search_schemes(
    db: Session, *, q: str | None, region: str | None, district: str | None, city: str | None,
    include_federal: bool, category: str | None, program_status: str | None, application_status: str | None,
    show_expired: bool, ids: str | None, sort: str, page: int, page_size: int,
) -> SchemesListResponse:
    stmt = select(GovernmentScheme).where(GovernmentScheme.is_active.is_(True))
    if ids:
        stmt = stmt.where(GovernmentScheme.id.in_(parse_ids(ids, 200) or [-1]))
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

    # The dataset is small (hundreds of rows); district matching on the JSON list is done in Python.
    rows = sorted((s for s in db.scalars(stmt).all() if _matches_district(s, district)), key=_sort_key(sort))
    items, total, total_pages = paginate(rows, page, page_size)
    return SchemesListResponse(items=[to_list_item(s) for s in items], total=total, page=page,
                               page_size=page_size, total_pages=total_pages)


def filter_options(db: Session) -> SchemeFiltersResponse:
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


# ------------------------------------------------------------------ eligibility
def check_eligibility(s: GovernmentScheme, profile: SchemeProfile) -> tuple[EligibilityResult, EligibilityOut]:
    """Evaluate a citizen profile (never stored) against the scheme's published rules."""
    data = profile.model_dump()
    if not data.get("district") and data.get("city") and data.get("region"):
        data["district"] = district_for_city(data["region"], data["city"])
    result = evaluate(s.region, s.districts, s.eligibility_rules, data)
    out = EligibilityOut(scheme_id=s.id, overall=result.overall, matched=result.matched, unmatched=result.unmatched,
                         unknown=result.unknown, manual=result.manual, score=result.score,
                         items=[i.__dict__ for i in result.items])
    return result, out


def recommend(db: Session, profile: SchemeProfile, limit: int, include_not_eligible: bool) -> RecommendationResponse:
    schemes = db.scalars(select(GovernmentScheme).where(
        GovernmentScheme.is_active.is_(True), GovernmentScheme.program_status.in_(["Active", "Verification Pending"]),
    )).all()
    ranked = []
    for s in schemes:
        result, out = check_eligibility(s, profile)
        if result.overall == "Not Eligible" and not include_not_eligible:
            continue
        item = to_list_item(s)
        ranked.append(RecommendationItem(
            scheme=item, eligibility=out,
            rank_score=rank_score(result, s.application_status, s.program_status, item.days_remaining),
        ))
    ranked.sort(key=lambda r: (-r.rank_score, r.scheme.name))
    return RecommendationResponse(items=ranked[:limit], evaluated=len(schemes),
                                  ranking_method="rule-based (published criteria match + application window + verification)")
