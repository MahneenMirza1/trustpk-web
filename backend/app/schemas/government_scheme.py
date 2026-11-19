"""Pydantic schemas for the Government Schemes module."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.data.pk_locations import REGIONS
from app.models.government_scheme import APPLICATION_STATUSES, PROGRAM_STATUSES
from app.services.schemes.eligibility import EDUCATION_LEVELS

ProgramStatus = Literal["Active", "Suspended", "Expired", "Verification Pending"]
ApplicationStatus = Literal["Open", "Closed", "Rolling", "Unknown"]
Overall = Literal["Eligible", "Potentially Eligible", "Not Eligible", "Insufficient Information"]

CATEGORIES = [
    "Social Protection",
    "Education & Scholarships",
    "Health & Nutrition",
    "Housing",
    "Loans & Business",
    "Agriculture & Livestock",
    "Skills & Employment",
    "Disability & Inclusion",
]


class SchemeListItem(BaseModel):
    id: int
    slug: str
    name: str
    region: str
    districts: list[str] | None
    category: str
    department: str
    short_description: str
    official_url: str
    apply_url: str | None
    program_status: ProgramStatus
    application_status: ApplicationStatus
    opening_date: date | None
    closing_date: date | None
    expiry_date: date | None
    last_verified_at: datetime | None
    is_demo: bool
    official_link_valid: bool
    days_remaining: int | None
    deadline_state: Literal["none", "upcoming", "closing_soon", "passed"]


class SchemeDetail(SchemeListItem):
    description: str | None
    benefits: list[str] | None
    eligibility_criteria: list[str] | None
    eligibility_rules: dict | None
    required_documents: list[str] | None
    application_process: list[str] | None
    helpline: str | None
    verification_notes: str | None
    official_link_reason: str
    updated_at: datetime


class SchemesListResponse(BaseModel):
    items: list[SchemeListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class FilterCount(BaseModel):
    value: str
    count: int


class SchemeFiltersResponse(BaseModel):
    regions: list[FilterCount]
    categories: list[FilterCount]
    program_statuses: list[FilterCount]
    application_statuses: list[FilterCount]
    total_active: int
    last_verified_at: datetime | None


class SchemeProfile(BaseModel):
    """Citizen profile used only for the eligibility calculation; never stored server-side."""

    age: int | None = Field(None, ge=0, le=120)
    gender: Literal["male", "female", "transgender"] | None = None
    region: str | None = None
    district: str | None = Field(None, max_length=100)
    city: str | None = Field(None, max_length=100)
    monthly_income: int | None = Field(None, ge=0, le=100_000_000)
    profession: str | None = Field(None, max_length=60)
    education_level: str | None = None
    employment_status: str | None = Field(None, max_length=40)
    marital_status: Literal["single", "married", "widowed", "divorced"] | None = None
    is_student: bool | None = None
    has_disability: bool | None = None
    is_bisp_beneficiary: bool | None = None
    is_pregnant_or_has_infant: bool | None = None
    pmt_score: float | None = Field(None, ge=0, le=100)
    land_acres: float | None = Field(None, ge=0, le=100_000)

    @field_validator("region")
    @classmethod
    def _region(cls, v):
        if v and v not in REGIONS:
            raise ValueError(f"region must be one of {REGIONS}")
        return v

    @field_validator("education_level")
    @classmethod
    def _edu(cls, v):
        if v and v not in EDUCATION_LEVELS:
            raise ValueError(f"education_level must be one of {EDUCATION_LEVELS}")
        return v


class CheckItemOut(BaseModel):
    criterion: str
    required: str
    user_value: str
    result: Literal["met", "not_met", "unknown", "manual"]
    note: str


class EligibilityOut(BaseModel):
    scheme_id: int
    overall: Overall
    matched: int
    unmatched: int
    unknown: int
    manual: int
    score: float
    items: list[CheckItemOut]


class RecommendationRequest(BaseModel):
    profile: SchemeProfile
    limit: int = Field(12, ge=1, le=50)
    include_not_eligible: bool = False


class RecommendationItem(BaseModel):
    scheme: SchemeListItem
    eligibility: EligibilityOut
    rank_score: float


class RecommendationResponse(BaseModel):
    items: list[RecommendationItem]
    evaluated: int
    ranking_method: str


# ------------------------------------------------------------------ admin
class SchemeWrite(BaseModel):
    name: str = Field(..., min_length=3, max_length=255)
    slug: str | None = Field(None, pattern=r"^[a-z0-9-]{3,160}$")
    region: str
    districts: list[str] | None = None
    category: str
    department: str = Field(..., min_length=2, max_length=255)
    short_description: str = Field(..., min_length=10, max_length=500)
    description: str | None = None
    benefits: list[str] | None = None
    eligibility_criteria: list[str] | None = None
    eligibility_rules: dict | None = None
    required_documents: list[str] | None = None
    application_process: list[str] | None = None
    official_url: str = Field(..., max_length=500)
    apply_url: str | None = Field(None, max_length=500)
    helpline: str | None = Field(None, max_length=100)
    opening_date: date | None = None
    closing_date: date | None = None
    expiry_date: date | None = None
    program_status: ProgramStatus = "Verification Pending"
    application_status: ApplicationStatus = "Unknown"
    verification_notes: str | None = None
    is_demo: bool = False

    @field_validator("region")
    @classmethod
    def _region(cls, v):
        if v not in REGIONS:
            raise ValueError(f"region must be one of {REGIONS}")
        return v

    @field_validator("category")
    @classmethod
    def _category(cls, v):
        if v not in CATEGORIES:
            raise ValueError(f"category must be one of {CATEGORIES}")
        return v


class SchemeUpdate(SchemeWrite):
    """Partial update: every field optional."""

    name: str | None = Field(None, min_length=3, max_length=255)
    region: str | None = None
    category: str | None = None
    department: str | None = Field(None, min_length=2, max_length=255)
    short_description: str | None = Field(None, min_length=10, max_length=500)
    official_url: str | None = Field(None, max_length=500)
    program_status: ProgramStatus | None = None
    application_status: ApplicationStatus | None = None
    is_demo: bool | None = None

    @field_validator("region")
    @classmethod
    def _region(cls, v):
        if v is not None and v not in REGIONS:
            raise ValueError(f"region must be one of {REGIONS}")
        return v

    @field_validator("category")
    @classmethod
    def _category(cls, v):
        if v is not None and v not in CATEGORIES:
            raise ValueError(f"category must be one of {CATEGORIES}")
        return v


class VerifyRequest(BaseModel):
    program_status: ProgramStatus | None = None
    note: str | None = Field(None, max_length=2000)


class AdminSchemeItem(SchemeListItem):
    is_active: bool
    open_review_items: int
    last_checked_at: datetime | None
    last_http_status: int | None


class ChangeLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    scheme_id: int
    scheme_name: str | None = None
    actor: str
    action: str
    changes: dict | None
    note: str | None
    created_at: datetime


class AdminSchemeDetail(SchemeDetail):
    is_active: bool
    last_checked_at: datetime | None
    last_http_status: int | None
    change_logs: list[ChangeLogOut]


class ReviewItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    scheme_id: int | None
    scheme_name: str | None = None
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


class SyncLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    trigger: str
    schemes_checked: int
    schemes_changed: int
    status_updates: int
    review_items_created: int
    failures: int
    discovered: int
    status: str
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None


class AdminStats(BaseModel):
    total: int
    active: int
    inactive: int
    by_program_status: dict[str, int]
    open_review_items: int
    high_severity_review_items: int
    last_sync: SyncLogOut | None


__all__ = [
    "APPLICATION_STATUSES", "PROGRAM_STATUSES", "CATEGORIES",
]
