"""Public API for the Government Schemes module."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.data.pk_locations import REGIONS, get_locations
from app.db.database import get_db
from app.schemas.government_scheme import (
    EligibilityOut,
    RecommendationRequest,
    RecommendationResponse,
    SchemeDetail,
    SchemeFiltersResponse,
    SchemeProfile,
    SchemesListResponse,
)
from app.services.schemes import catalog

router = APIRouter(prefix="/api/schemes", tags=["Government Schemes"])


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
    return catalog.search_schemes(
        db, q=q, region=region, district=district, city=city, include_federal=include_federal, category=category,
        program_status=program_status, application_status=application_status, show_expired=show_expired,
        ids=ids, sort=sort, page=page, page_size=page_size,
    )


@router.get("/filters", response_model=SchemeFiltersResponse)
def scheme_filters(db: Session = Depends(get_db)):
    return catalog.filter_options(db)


@router.get("/locations")
def scheme_locations():
    """Region -> district -> city reference data for dependent filters."""
    return {"regions": REGIONS, "locations": get_locations()}


@router.post("/recommendations", response_model=RecommendationResponse)
def recommend_schemes(req: RecommendationRequest, db: Session = Depends(get_db)):
    """Rank schemes for a citizen profile with the transparent rule engine. The profile is not stored."""
    return catalog.recommend(db, req.profile, req.limit, req.include_not_eligible)


@router.get("/{id_or_slug}", response_model=SchemeDetail)
def get_scheme(id_or_slug: str, db: Session = Depends(get_db)):
    return catalog.to_detail(catalog.get_scheme(db, id_or_slug))


@router.post("/{id_or_slug}/eligibility", response_model=EligibilityOut)
def check_scheme_eligibility(id_or_slug: str, profile: SchemeProfile, db: Session = Depends(get_db)):
    return catalog.check_eligibility(catalog.get_scheme(db, id_or_slug), profile)[1]
