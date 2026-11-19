"""Pydantic schemas for the Scholarships module."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.scholarship import DEGREE_LEVELS, FUNDING_TYPES

ProgramStatus = Literal["Active", "Expired", "Verification Pending"]
ApplicationStatus = Literal["Open", "Upcoming", "Closed", "Unknown"]
Overall = Literal["Eligible", "Potentially Eligible", "Not Eligible", "Insufficient Information"]
Level = Literal["bachelors", "masters", "phd", "postdoc", "research", "short_course"]
EducationLevel = Literal["matric", "intermediate", "bachelors_2yr", "bachelors", "masters", "mphil", "phd"]


class ScholarshipListItem(BaseModel):
    id: int
    slug: str
    name: str
    provider: str
    provider_type: str
    country: str
    university: str | None
    degree_levels: list[str]
    fields: list[str] | None
    program_type: str
    funding_type: str
    covers_tuition: bool | None
    covers_stipend: bool | None
    covers_accommodation: bool | None
    covers_travel: bool | None
    description: str
    min_cgpa: float | None
    min_percentage: float | None
    ielts_min: float | None
    max_age: int | None
    province_restriction: list[str] | None
    opening_date: date | None
    deadline: date | None
    window_note: str | None
    official_url: str
    apply_url: str | None
    program_status: ProgramStatus
    application_status: ApplicationStatus
    last_verified_at: datetime | None
    created_at: datetime
    official_link_valid: bool
    days_remaining: int | None
    deadline_state: Literal["none", "upcoming", "closing_soon", "passed"]
    relevance: float | None = None  # semantic relevance to the search query (0..1)


class ScholarshipDetail(ScholarshipListItem):
    benefits: list[str] | None
    eligibility_criteria: list[str] | None
    eligibility_rules: dict | None
    language_requirements: str | None
    required_education: str | None
    nationality_restriction: str | None
    required_documents: list[str] | None
    application_process: list[str] | None
    program_end_date: date | None
    source_url: str
    link_vouched_by: str | None
    verification_notes: str | None
    official_link_reason: str
    updated_at: datetime


class ScholarshipsListResponse(BaseModel):
    items: list[ScholarshipListItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    search_method: str | None = None


class FilterCount(BaseModel):
    value: str
    count: int


class ScholarshipFilters(BaseModel):
    countries: list[FilterCount]
    providers: list[FilterCount]
    universities: list[FilterCount]
    degree_levels: list[FilterCount]
    funding_types: list[FilterCount]
    application_statuses: list[FilterCount]
    program_statuses: list[FilterCount]


class DashboardStats(BaseModel):
    total_verified: int
    total_listed: int
    fully_funded: int
    open_now: int
    upcoming_windows: int
    deadlines_next_30_days: int
    recently_added: list[ScholarshipListItem]
    upcoming_deadlines: list[ScholarshipListItem]
    last_verified_at: datetime | None


class StudentProfile(BaseModel):
    """Academic profile used only for matching; never stored server-side."""

    nationality: str | None = Field("Pakistan", max_length=60)
    province: str | None = Field(None, max_length=60)
    age: int | None = Field(None, ge=10, le=90)
    current_education: EducationLevel | None = None
    education_years: int | None = Field(None, ge=8, le=25)
    cgpa: float | None = Field(None, ge=0, le=5)
    cgpa_scale: float | None = Field(4.0, gt=0, le=5)
    percentage: float | None = Field(None, ge=0, le=100)
    desired_degree: Level | None = None
    field_of_study: str | None = Field(None, max_length=120)
    research_interests: str | None = Field(None, max_length=500)
    has_research_experience: bool | None = None
    work_experience_years: float | None = Field(None, ge=0, le=60)
    ielts: float | None = Field(None, ge=0, le=9)
    toefl: int | None = Field(None, ge=0, le=120)
    gre_total: int | None = Field(None, ge=260, le=340)
    financial_need: bool | None = None
    monthly_family_income: int | None = Field(None, ge=0, le=100_000_000)
    achievements: str | None = Field(None, max_length=500)
    preferred_countries: list[str] = Field(default_factory=list, max_length=15)
    career_goals: str | None = Field(None, max_length=500)


class CheckItemOut(BaseModel):
    criterion: str
    required: str
    user_value: str
    result: Literal["met", "not_met", "unknown", "manual"]
    note: str


class EligibilityOut(BaseModel):
    scholarship_id: int
    overall: Overall
    matched: int
    unmatched: int
    unknown: int
    manual: int
    items: list[CheckItemOut]
    disclaimer: str = ("This is guidance based on published criteria, not an official decision. "
                       "Only the scholarship provider can approve applications.")


class MatchRequest(BaseModel):
    profile: StudentProfile
    limit: int = Field(12, ge=1, le=50)
    include_not_eligible: bool = False


class MatchItem(BaseModel):
    scholarship: ScholarshipListItem
    eligibility: EligibilityOut
    relevance: float
    rank_score: float
    reasons: list[str]


class MatchResponse(BaseModel):
    items: list[MatchItem]
    evaluated: int
    matching_method: str
    disclaimer: str = ("Matches are ranked by semantic relevance and published criteria. They are not admission or "
                       "scholarship decisions.")


# ------------------------------------------------------------------ admin
class ScholarshipWrite(BaseModel):
    name: str = Field(..., min_length=3, max_length=300)
    slug: str | None = Field(None, pattern=r"^[a-z0-9-]{3,160}$")
    provider: str = Field(..., min_length=2, max_length=255)
    provider_type: Literal["government", "university", "foundation", "international_org"] = "government"
    country: str = Field(..., min_length=2, max_length=100)
    university: str | None = None
    degree_levels: list[Level] = Field(..., min_length=1)
    fields: list[str] | None = None
    program_type: Literal["coursework", "research", "both"] = "both"
    funding_type: str = "not_verified"
    covers_tuition: bool | None = None
    covers_stipend: bool | None = None
    covers_accommodation: bool | None = None
    covers_travel: bool | None = None
    benefits: list[str] | None = None
    description: str = Field(..., min_length=10)
    eligibility_criteria: list[str] | None = None
    eligibility_rules: dict | None = None
    language_requirements: str | None = None
    required_education: str | None = None
    nationality_restriction: str | None = None
    province_restriction: list[str] | None = None
    required_documents: list[str] | None = None
    application_process: list[str] | None = None
    opening_date: date | None = None
    deadline: date | None = None
    window_note: str | None = Field(None, max_length=500)
    program_end_date: date | None = None
    official_url: str = Field(..., max_length=500)
    apply_url: str | None = Field(None, max_length=500)
    source_url: str | None = Field(None, max_length=500)
    link_vouched_by: str | None = Field(None, max_length=500)
    program_status: ProgramStatus = "Verification Pending"
    application_status: ApplicationStatus = "Unknown"
    verification_notes: str | None = None

    @field_validator("funding_type")
    @classmethod
    def _funding(cls, v):
        if v not in FUNDING_TYPES:
            raise ValueError(f"funding_type must be one of {FUNDING_TYPES}")
        return v


class ScholarshipUpdate(ScholarshipWrite):
    name: str | None = Field(None, min_length=3, max_length=300)
    provider: str | None = Field(None, min_length=2, max_length=255)
    provider_type: Literal["government", "university", "foundation", "international_org"] | None = None
    country: str | None = Field(None, min_length=2, max_length=100)
    degree_levels: list[Level] | None = None
    program_type: Literal["coursework", "research", "both"] | None = None
    funding_type: str | None = None
    description: str | None = Field(None, min_length=10)
    official_url: str | None = Field(None, max_length=500)
    program_status: ProgramStatus | None = None
    application_status: ApplicationStatus | None = None

    @field_validator("funding_type")
    @classmethod
    def _funding(cls, v):
        if v is not None and v not in FUNDING_TYPES:
            raise ValueError(f"funding_type must be one of {FUNDING_TYPES}")
        return v


class VerifyRequest(BaseModel):
    note: str | None = Field(None, max_length=2000)
    program_status: ProgramStatus | None = None


class ChangeLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    scholarship_id: int
    scholarship_name: str | None = None
    actor: str
    action: str
    changes: dict | None
    note: str | None
    evidence_url: str | None
    created_at: datetime


class AdminScholarshipItem(ScholarshipListItem):
    is_active: bool
    open_review_items: int
    last_checked_at: datetime | None
    last_http_status: int | None


class AdminScholarshipDetail(ScholarshipDetail):
    is_active: bool
    last_checked_at: datetime | None
    last_http_status: int | None
    change_logs: list[ChangeLogOut]


class ReviewItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    scholarship_id: int | None
    scholarship_name: str | None = None
    kind: str
    severity: str
    message: str
    source_url: str | None
    details: dict | None
    status: str
    resolution_note: str | None
    created_at: datetime
    resolved_at: datetime | None


class ResolveRequest(BaseModel):
    status: Literal["resolved", "dismissed"]
    note: str | None = Field(None, max_length=2000)


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    source: str
    name: str
    url: str
    source_url: str
    evidence: str | None
    suggested: dict | None
    status: str
    duplicate_of_id: int | None
    scholarship_id: int | None
    note: str | None
    created_at: datetime


class CandidateDecision(BaseModel):
    ids: list[int] = Field(..., min_length=1, max_length=500)
    note: str | None = Field(None, max_length=1000)


class DuplicatePair(BaseModel):
    a: ScholarshipListItem
    b: ScholarshipListItem
    similarity: float


class MergeRequest(BaseModel):
    keep_id: int
    remove_id: int


class SyncLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    trigger: str
    checked: int
    changed: int
    status_updates: int
    candidates_found: int
    review_items_created: int
    failures: int
    status: str
    log: list | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None


class AdminStats(BaseModel):
    total: int
    active: int
    by_program_status: dict[str, int]
    by_application_status: dict[str, int]
    pending_candidates: int
    open_review_items: int
    high_severity_review_items: int
    deadlines_next_30_days: int
    embedding_model: str
    last_sync: SyncLogOut | None


__all__ = ["DEGREE_LEVELS"]
