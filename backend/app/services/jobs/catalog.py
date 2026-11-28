"""Public read side of the Jobs module: search, filter options, official sources and throttled on-demand sync."""

import asyncio
import math
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.government_job import GovernmentJob, JobSyncLog
from app.schemas.government_job import (
    FilterOptionCount,
    JobFiltersResponse,
    JobListItem,
    JobsListResponse,
    OfficialSourceSummary,
)
from app.services.jobs.scrapers import ALL_SCRAPERS, SCRAPER_MAP
from app.services.jobs.scrapers.base import PROVINCES
from app.services.jobs.sync_service import JobSyncService

OPEN_STATUSES = ("Active", "Closing Soon")

# Public on-demand sync is throttled so anonymous callers cannot hammer the government portals.
SYNC_COOLDOWN = timedelta(minutes=15)
_SYNC_LOCK = asyncio.Lock()

PROVINCIAL_PSC = "Provincial Public Service Commission"
PORTALS: dict[str, tuple[str, str]] = {  # source code -> (portal type, description)
    "PPSC": (PROVINCIAL_PSC, "Constitutional body recruiting civil servants for the Government of the Punjab."),
    "FPSC": ("Federal Public Service Commission",
             "Federal constitutional agency recruiting for BS-16 and above across federal ministries."),
    "SPSC": (PROVINCIAL_PSC, "Statutory body conducting recruitment for Government of Sindh public services."),
    "KPPSC": (PROVINCIAL_PSC, "Provincial recruitment commission for Khyber Pakhtunkhwa civil service cadres."),
    "BPSC": (PROVINCIAL_PSC, "Provincial recruitment commission for Balochistan civil administrative posts."),
    "NJP": ("National Federal Job Portal", "Official digital recruitment gateway of the Government of Pakistan."),
    "OTS": ("Public Sector Testing Service",
            "Authorized testing agency managing recruitment for federal and provincial bodies."),
}
DEFAULT_PORTAL = ("Government Recruitment Agency", "Verified Pakistani government recruitment portal.")

QUALIFICATIONS = [
    ("Matric / Intermediate", "Matric / Intermediate"),
    ("Bachelors", "Bachelor's Degree (14/16 Years)"),
    ("Masters", "Master's Degree (16/18 Years)"),
    ("PhD", "Doctorate / PhD"),
]


def get_job(db: Session, job_id: int) -> GovernmentJob:
    job = db.get(GovernmentJob, job_id)
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Government job not found")
    return job


def _contains(*columns, text: str):
    like = f"%{text}%"
    return or_(*(c.ilike(like) for c in columns))


def search_jobs(
    db: Session, *, province: str | None, category: str | None, keyword: str | None, qualification: str | None,
    department: str | None, bps: str | None, job_status: str | None, source: str | None, show_expired: bool,
    page: int, page_size: int,
) -> JobsListResponse:
    query = select(GovernmentJob)
    if job_status:
        query = query.where(GovernmentJob.status == job_status)
    elif not show_expired:
        query = query.where(GovernmentJob.status.in_(OPEN_STATUSES))

    def clean(value: str | None) -> str:
        return value.strip() if value else ""

    if clean(province) and province != "All Pakistan":
        # Provincial quota or the all-Pakistan federal quota
        query = query.where(or_(GovernmentJob.province.ilike(f"%{clean(province)}%"),
                                GovernmentJob.province == "All Pakistan"))
    if clean(category):
        query = query.where(GovernmentJob.category.ilike(f"%{clean(category)}%"))
    if clean(keyword):
        query = query.where(_contains(GovernmentJob.title, GovernmentJob.organization, GovernmentJob.department,
                                      GovernmentJob.qualification, GovernmentJob.description,
                                      GovernmentJob.case_number, text=clean(keyword)))
    if clean(qualification):
        query = query.where(_contains(GovernmentJob.qualification, GovernmentJob.degree_level, text=clean(qualification)))
    if clean(department):
        query = query.where(_contains(GovernmentJob.department, GovernmentJob.organization, text=clean(department)))
    if clean(bps):
        query = query.where(GovernmentJob.pay_scale.ilike(f"%{clean(bps).replace('BPS-', '').replace('BS-', '')}%"))
    if clean(source):
        query = query.where(GovernmentJob.official_source_code.ilike(clean(source)))

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = db.scalars(query.order_by(GovernmentJob.application_deadline.asc().nulls_last(), GovernmentJob.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return JobsListResponse(
        items=[JobListItem.model_validate(j) for j in rows],
        total=total, page=page, page_size=page_size, total_pages=max(1, math.ceil(total / page_size)),
        # Echo the filters as received, so the client can show what was applied.
        active_filters={
            "province": province, "category": category, "keyword": keyword, "qualification": qualification,
            "department": department, "bps": bps, "status": job_status, "source": source,
            "show_expired": show_expired,
        },
    )


def filter_options(db: Session) -> JobFiltersResponse:
    """Filter options with counts of open vacancies."""
    is_open = GovernmentJob.status.in_(OPEN_STATUSES)
    n = func.count(GovernmentJob.id)

    def grouped(*columns):
        return db.execute(select(*columns, n).where(is_open).group_by(*columns).order_by(n.desc())).all()

    by_province = dict(db.execute(select(GovernmentJob.province, n).where(is_open)
                                  .group_by(GovernmentJob.province)).all())
    return JobFiltersResponse(
        provinces=[FilterOptionCount(value=p, label=p, count=by_province.get(p, 0)) for p in PROVINCES],
        categories=[FilterOptionCount(value=c, label=c, count=k) for c, k in grouped(GovernmentJob.category) if c],
        pay_scales=[FilterOptionCount(value=p, label=p, count=k) for p, k in grouped(GovernmentJob.pay_scale) if p][:10],
        qualifications=[FilterOptionCount(value=v, label=label, count=0) for v, label in QUALIFICATIONS],
        sources=[FilterOptionCount(value=code, label=f"{name} ({code})", count=k)
                 for code, name, k in grouped(GovernmentJob.official_source_code, GovernmentJob.official_source)],
        total_active_jobs=db.execute(select(n).where(is_open)).scalar_one(),
    )


def official_sources(db: Session) -> list[OfficialSourceSummary]:
    """The official recruitment portals with job counts and the result of their last sync."""
    summaries = []
    for scraper in ALL_SCRAPERS:
        code = scraper.source_code
        of_source = GovernmentJob.official_source_code == code
        total = db.execute(select(func.count(GovernmentJob.id)).where(of_source)).scalar_one()
        active = db.execute(select(func.count(GovernmentJob.id)).where(
            of_source, GovernmentJob.status.in_(OPEN_STATUSES))).scalar_one()
        last_log = db.scalars(select(JobSyncLog).where(JobSyncLog.source_code == code)
                              .order_by(JobSyncLog.id.desc())).first()
        portal_type, description = PORTALS.get(code, DEFAULT_PORTAL)
        summaries.append(OfficialSourceSummary(
            code=code, name=scraper.source_name, website=scraper.source_website, portal_type=portal_type,
            description=description,
            status="Active" if last_log and last_log.status == "success" else "Operational",
            last_synced_at=last_log.completed_at if last_log else None, total_jobs=total, active_jobs=active,
        ))
    return summaries


def _recently_synced(db: Session, source_code: str, now: datetime) -> bool:
    """True if the source's last completed sync is inside the public cooldown window."""
    last = db.scalar(
        select(JobSyncLog.completed_at)
        .where(JobSyncLog.source_code == source_code, JobSyncLog.completed_at.is_not(None))
        .order_by(JobSyncLog.id.desc())
        .limit(1)
    )
    if last is None:
        return False
    if last.tzinfo is None:  # SQLite returns naive datetimes
        last = last.replace(tzinfo=timezone.utc)
    return now - last < SYNC_COOLDOWN


async def sync(db: Session, source: str | None, is_admin: bool) -> dict[str, Any]:
    """Refresh jobs from one or all official portals.

    Public callers are rate-limited: a portal checked in the last 15 minutes is not scraped again,
    and only one sync runs at a time. Administrators skip the cooldown.
    """
    codes = [scraper.source_code for scraper in ALL_SCRAPERS]
    if source:
        source = source.strip().upper()
        if source not in SCRAPER_MAP:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown official source: {source}")
        codes = [source]

    if _SYNC_LOCK.locked():
        raise HTTPException(status.HTTP_409_CONFLICT, "A sync is already in progress. Please try again shortly.")

    async with _SYNC_LOCK:
        now = datetime.now(timezone.utc)
        service = JobSyncService(db)
        results, skipped = [], []
        for code in codes:
            if not is_admin and _recently_synced(db, code, now):
                skipped.append(code)
                continue
            results.append(await service.sync_source(code))
        if results and not source:
            service.refresh_deadlines_and_statuses()

    minutes = int(SYNC_COOLDOWN.total_seconds() // 60)
    if not results:
        message = f"Already checked within the last {minutes} minutes; showing the latest verified data."
    elif skipped:
        message = f"Synced {len(results)} source(s); {len(skipped)} were checked within the last {minutes} minutes."
    else:
        message = "Sync completed for " + (source or "all sources")
    response: dict[str, Any] = {"message": message, "skipped": skipped}
    if source:
        response["result"] = results[0] if results else None
    else:
        response["results"] = results
    return response
