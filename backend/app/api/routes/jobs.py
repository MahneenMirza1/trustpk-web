"""Public API for the Government Jobs module."""

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.api.deps import is_admin_token
from app.db.database import get_db
from app.schemas.government_job import (
    EligibilityCheckRequest,
    EligibilityCheckResult,
    JobDetail,
    JobFiltersResponse,
    JobsListResponse,
    OfficialSourceSummary,
)
from app.services.jobs import catalog
from app.services.jobs.eligibility import evaluate_job_eligibility

router = APIRouter(prefix="/api/jobs", tags=["Government Jobs"])


@router.get("", response_model=JobsListResponse)
def get_jobs(
    province: str | None = Query(None, description="Province filter (e.g., Punjab, Sindh)"),
    category: str | None = Query(None, description="Job category (e.g., IT / Computer Science)"),
    keyword: str | None = Query(None, description="Search query for title, dept, or organization"),
    qualification: str | None = Query(None, description="Qualification filter"),
    department: str | None = Query(None, description="Department name"),
    bps: str | None = Query(None, description="Pay scale / BPS number"),
    status: str | None = Query(None, description="Status filter (Active, Closing Soon, Expired)"),
    source: str | None = Query(None, description="Official source code (PPSC, NJP, etc.)"),
    show_expired: bool = Query(False, description="Whether to include expired jobs"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(15, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
):
    """Verified government job opportunities, soonest deadline first."""
    return catalog.search_jobs(
        db, province=province, category=category, keyword=keyword, qualification=qualification,
        department=department, bps=bps, job_status=status, source=source, show_expired=show_expired,
        page=page, page_size=page_size,
    )


@router.get("/filters", response_model=JobFiltersResponse)
def get_job_filters(db: Session = Depends(get_db)):
    """Available filter options with open-vacancy counts."""
    return catalog.filter_options(db)


@router.get("/sources", response_model=list[OfficialSourceSummary])
def get_sources_status(db: Session = Depends(get_db)):
    """The official government recruitment portals and their sync status."""
    return catalog.official_sources(db)


@router.get("/{job_id}", response_model=JobDetail)
def get_job_detail(job_id: int, db: Session = Depends(get_db)):
    return JobDetail.model_validate(catalog.get_job(db, job_id))


@router.post("/sync")
async def trigger_jobs_sync(
    source: str | None = Query(None, description="Specific source code to sync (or all if omitted)"),
    x_admin_token: str | None = Header(None),
    db: Session = Depends(get_db),
):
    """Refresh jobs from the official portals. Public callers are throttled; a valid X-Admin-Token is not."""
    return await catalog.sync(db, source, is_admin=is_admin_token(x_admin_token))


@router.post("/check-eligibility", response_model=EligibilityCheckResult)
def check_job_eligibility(req: EligibilityCheckRequest, db: Session = Depends(get_db)):
    """Compare a candidate profile with the advertisement's published requirements."""
    return evaluate_job_eligibility(catalog.get_job(db, req.job_id), req)
