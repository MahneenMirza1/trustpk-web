"""Public API for the Scholarships module."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.scholarship import (
    DashboardStats,
    EligibilityOut,
    MatchRequest,
    MatchResponse,
    ScholarshipDetail,
    ScholarshipFilters,
    ScholarshipListItem,
    ScholarshipsListResponse,
    StudentProfile,
)
from app.services.scholarships import catalog

router = APIRouter(prefix="/api/scholarships", tags=["Scholarships"])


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
    return catalog.search_scholarships(
        db, q=q, country=country, university=university, degree=degree, field=field, max_min_cgpa=max_min_cgpa,
        funding=funding, provider=provider, province=province, application_status=application_status,
        program_status=program_status, deadline_before=deadline_before, ielts=ielts, program_type=program_type,
        show_expired=show_expired, ids=ids, sort=sort, page=page, page_size=page_size,
    )


@router.get("/filters", response_model=ScholarshipFilters)
def scholarship_filters(db: Session = Depends(get_db)):
    return catalog.filter_options(db)


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)):
    return catalog.dashboard_stats(db)


@router.get("/calendar", response_model=list[ScholarshipListItem])
def deadline_calendar(start: date = Query(...), end: date = Query(...), db: Session = Depends(get_db)):
    """Scholarships with a verified deadline or opening date inside [start, end]."""
    return catalog.calendar(db, start, end)


@router.post("/matches", response_model=MatchResponse)
def match_scholarships(req: MatchRequest, db: Session = Depends(get_db)):
    """Semantic + rule-based recommendations. The profile is processed in memory and never stored."""
    return catalog.match(db, req.profile.model_dump(), req.limit, req.include_not_eligible)


@router.get("/{id_or_slug}", response_model=ScholarshipDetail)
def get_scholarship(id_or_slug: str, db: Session = Depends(get_db)):
    return catalog.to_detail(catalog.get_scholarship(db, id_or_slug))


@router.post("/{id_or_slug}/eligibility", response_model=EligibilityOut)
def check_eligibility(id_or_slug: str, profile: StudentProfile, db: Session = Depends(get_db)):
    return catalog.check_eligibility(catalog.get_scholarship(db, id_or_slug), profile.model_dump())
