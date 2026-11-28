"""Public read side of the Scholarships module: lookup, semantic search, filters, stats, calendar and matching."""

from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.scholarship import Scholarship
from app.schemas.scholarship import (
    DashboardStats,
    EligibilityOut,
    MatchItem,
    MatchResponse,
    ScholarshipDetail,
    ScholarshipFilters,
    ScholarshipListItem,
    ScholarshipsListResponse,
)
from app.services.common import paginate, parse_ids, value_counts
from app.services.schemes.status import deadline_info  # same countdown rules as schemes
from app.services.scholarships.embeddings import get_embedder, normalise_similarity
from app.services.scholarships.links import classify_link
from app.services.scholarships.matching import (
    FieldSimilarity,
    combined_relevance,
    evaluate_profile,
    recommend,
    similarities,
)

APP_ORDER = {"Open": 0, "Upcoming": 1, "Unknown": 2, "Closed": 3}
FUNDING_ORDER = {"fully_funded": 0, "partially_funded": 1, "varies": 2, "not_verified": 3}
SEARCH_KEYWORD_BONUS = 0.25  # added when the search text appears literally in name/provider/country/fields
MIN_RELEVANCE = 0.3          # search results below this are dropped
ALL_FIELDS_RELEVANCE = 0.35  # "All fields" scholarships stay visible for any field filter

_LIST_FIELDS = (
    "id", "slug", "name", "provider", "provider_type", "country", "university", "degree_levels", "fields",
    "program_type", "funding_type", "covers_tuition", "covers_stipend", "covers_accommodation", "covers_travel",
    "description", "min_cgpa", "min_percentage", "ielts_min", "max_age", "province_restriction", "opening_date",
    "deadline", "window_note", "official_url", "apply_url", "program_status", "application_status",
    "last_verified_at", "created_at",
)
_DETAIL_FIELDS = (
    "benefits", "eligibility_criteria", "eligibility_rules", "language_requirements", "required_education",
    "nationality_restriction", "required_documents", "application_process", "program_end_date", "source_url",
    "link_vouched_by", "verification_notes", "updated_at",
)


# ------------------------------------------------------------------ serializers
def to_list_item(s: Scholarship, cls=ScholarshipListItem, relevance: float | None = None, **extra):
    return cls(
        **{f: getattr(s, f) for f in _LIST_FIELDS},
        official_link_valid=classify_link(s.apply_url or s.official_url, s.link_vouched_by)[0],
        relevance=relevance, **deadline_info(s.deadline, s.application_status), **extra,
    )


def to_detail(s: Scholarship, cls=ScholarshipDetail, **extra):
    return cls(
        **to_list_item(s).model_dump(), **{f: getattr(s, f) for f in _DETAIL_FIELDS},
        official_link_reason=classify_link(s.official_url, s.link_vouched_by)[1], **extra,
    )


def to_eligibility_out(s: Scholarship, result) -> EligibilityOut:
    return EligibilityOut(scholarship_id=s.id, overall=result.overall, matched=result.matched, unmatched=result.unmatched,
                          unknown=result.unknown, manual=result.manual, items=[i.__dict__ for i in result.items])


# ------------------------------------------------------------------ queries
def get_scholarship(db: Session, id_or_slug: str, public: bool = True) -> Scholarship:
    """By numeric id or slug. Inactive scholarships are hidden from the public API."""
    match = Scholarship.id == int(id_or_slug) if id_or_slug.isdigit() else Scholarship.slug == id_or_slug
    s = db.scalar(select(Scholarship).where(match))
    if not s or (public and not s.is_active):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scholarship not found.")
    return s


def _rank_by_relevance(db: Session, rows: list[Scholarship], q: str | None, field: str | None):
    """Semantic search: keep rows relevant to the query/field. Returns (rows, {id: relevance}, method)."""
    embedder = get_embedder()
    sims = similarities(db, embedder.embed_query(" ".join(x for x in (q, field) if x)), [s.id for s in rows])
    keyword = (q or field or "").strip().lower()
    field_sim = FieldSimilarity()
    relevance: dict[int, float] = {}
    kept = []
    for s in rows:
        field_score, _ = field_sim.best_field(field or q or "", s.fields)
        rel = combined_relevance(normalise_similarity(sims.get(s.id, 0.0), embedder), field_score)
        haystack = f"{s.name} {s.provider} {s.country} {' '.join(s.fields or [])}".lower()
        if keyword and keyword in haystack:
            rel = min(1.0, rel + SEARCH_KEYWORD_BONUS)
        if field and (s.fields or ["All fields"])[0].startswith("All fields"):
            rel = max(rel, ALL_FIELDS_RELEVANCE)
        if rel >= MIN_RELEVANCE:
            relevance[s.id] = round(rel, 3)
            kept.append(s)
    return kept, relevance, embedder.name


def _sort(rows: list[Scholarship], sort: str, relevance: dict[int, float]) -> None:
    if sort == "deadline":
        rows.sort(key=lambda s: (s.deadline is None or s.deadline < date.today(), s.deadline or date.max, s.name))
    elif sort == "newest":
        rows.sort(key=lambda s: s.created_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    elif sort == "funding":
        rows.sort(key=lambda s: (FUNDING_ORDER.get(s.funding_type, 9), APP_ORDER.get(s.application_status, 9), s.name))
    else:
        rows.sort(key=lambda s: (-relevance.get(s.id, 0), s.program_status != "Active",
                                 APP_ORDER.get(s.application_status, 9), FUNDING_ORDER.get(s.funding_type, 9), s.name))


def search_scholarships(
    db: Session, *, q: str | None, country: str | None, university: str | None, degree: str | None,
    field: str | None, max_min_cgpa: float | None, funding: str | None, provider: str | None, province: str | None,
    application_status: str | None, program_status: str | None, deadline_before: date | None, ielts: str | None,
    program_type: str | None, show_expired: bool, ids: str | None, sort: str, page: int, page_size: int,
) -> ScholarshipsListResponse:
    stmt = select(Scholarship).where(Scholarship.is_active.is_(True))
    if ids:
        stmt = stmt.where(Scholarship.id.in_(parse_ids(ids, 300) or [-1]))
    for column, value in ((Scholarship.country, country), (Scholarship.university, university),
                          (Scholarship.funding_type, funding), (Scholarship.provider, provider),
                          (Scholarship.application_status, application_status)):
        if value:
            stmt = stmt.where(column == value)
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
    rows = list(db.scalars(stmt).all())

    # JSON-list filters (small dataset; done in Python for DB portability)
    if degree:
        rows = [s for s in rows if degree in (s.degree_levels or [])]
    if province:
        rows = [s for s in rows if not s.province_restriction or province in s.province_restriction]

    relevance: dict[int, float] = {}
    method = None
    if " ".join(x for x in (q, field) if x).strip():
        rows, relevance, method = _rank_by_relevance(db, rows, q, field)

    _sort(rows, sort, relevance)
    items, total, total_pages = paginate(rows, page, page_size)
    return ScholarshipsListResponse(
        items=[to_list_item(s, relevance=relevance.get(s.id)) for s in items],
        total=total, page=page, page_size=page_size, total_pages=total_pages, search_method=method,
    )


def filter_options(db: Session) -> ScholarshipFilters:
    rows = db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True))).all()
    return ScholarshipFilters(
        countries=value_counts(s.country for s in rows), providers=value_counts(s.provider for s in rows),
        universities=value_counts(s.university for s in rows),
        degree_levels=value_counts(level for s in rows for level in s.degree_levels or []),
        funding_types=value_counts(s.funding_type for s in rows),
        application_statuses=value_counts(s.application_status for s in rows),
        program_statuses=value_counts(s.program_status for s in rows),
    )


def dashboard_stats(db: Session) -> DashboardStats:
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
        recently_added=[to_list_item(s) for s in recent],
        upcoming_deadlines=[to_list_item(s) for s in upcoming_deadlines],
        last_verified_at=max((s.last_verified_at for s in rows if s.last_verified_at), default=None),
    )


def calendar(db: Session, start: date, end: date) -> list[ScholarshipListItem]:
    """Scholarships with a verified deadline or opening date inside [start, end] (at most ~16 months)."""
    if (end - start).days > 500 or end < start:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid range (max ~16 months).")
    rows = db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True), or_(
        Scholarship.deadline.between(start, end), Scholarship.opening_date.between(start, end)))).all()
    return [to_list_item(s) for s in sorted(rows, key=lambda s: s.deadline or s.opening_date)]


# ------------------------------------------------------------------ eligibility and matching
def check_eligibility(s: Scholarship, profile: dict) -> EligibilityOut:
    return to_eligibility_out(s, evaluate_profile(s, profile, FieldSimilarity()))


def match(db: Session, profile: dict, limit: int, include_not_eligible: bool) -> MatchResponse:
    """Semantic + rule-based recommendations. The profile is processed in memory and never stored."""
    ranked, method, evaluated = recommend(db, profile, limit, include_not_eligible)
    return MatchResponse(
        items=[MatchItem(scholarship=to_list_item(r["scholarship"]),
                         eligibility=to_eligibility_out(r["scholarship"], r["result"]),
                         relevance=r["relevance"], rank_score=r["rank_score"], reasons=r["reasons"]) for r in ranked],
        evaluated=evaluated, matching_method=f"{method} embeddings + pgvector cosine search + rule-based eligibility",
    )
