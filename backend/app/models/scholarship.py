"""Scholarships module models.

Program status (does the scholarship programme still exist?) is separate from application status
(is the current application window open?). A closed window never means the programme has ended.
"""

from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

EMBEDDING_DIM = 384
# pgvector on PostgreSQL; plain JSON list on SQLite (tests).
EmbeddingType = Vector(EMBEDDING_DIM).with_variant(JSON(), "sqlite")

PROGRAM_STATUSES = ["Active", "Expired", "Verification Pending"]
APPLICATION_STATUSES = ["Open", "Upcoming", "Closed", "Unknown"]
DEGREE_LEVELS = ["bachelors", "masters", "phd", "postdoc", "research", "short_course"]
FUNDING_TYPES = ["fully_funded", "partially_funded", "varies", "not_verified"]


class Scholarship(Base):
    __tablename__ = "scholarships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    provider_type: Mapped[str] = mapped_column(String(50), nullable=False)  # government | university | foundation | international_org
    country: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # host country, or "Multiple"
    university: Mapped[str | None] = mapped_column(String(255), nullable=True)

    degree_levels: Mapped[list] = mapped_column(JSON, nullable=False)
    fields: Mapped[list | None] = mapped_column(JSON, nullable=True)  # ["All fields"] or specific fields
    program_type: Mapped[str] = mapped_column(String(30), default="both", nullable=False)  # coursework | research | both

    funding_type: Mapped[str] = mapped_column(String(30), default="not_verified", nullable=False, index=True)
    covers_tuition: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    covers_stipend: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    covers_accommodation: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    covers_travel: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    benefits: Mapped[list | None] = mapped_column(JSON, nullable=True)

    description: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_criteria: Mapped[list | None] = mapped_column(JSON, nullable=True)
    eligibility_rules: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Denormalised from rules for fast filtering
    min_cgpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    ielts_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_education: Mapped[str | None] = mapped_column(Text, nullable=True)
    nationality_restriction: Mapped[str | None] = mapped_column(String(255), nullable=True)
    province_restriction: Mapped[list | None] = mapped_column(JSON, nullable=True)

    required_documents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    application_process: Mapped[list | None] = mapped_column(JSON, nullable=True)

    opening_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    window_note: Mapped[str | None] = mapped_column(String(500), nullable=True)  # e.g. "April–September 2027"
    program_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    apply_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)  # page the facts were read from
    # Official page that links to official_url/apply_url (e.g. EU catalogue -> consortium site)
    link_vouched_by: Mapped[str | None] = mapped_column(String(500), nullable=True)

    program_status: Mapped[str] = mapped_column(String(30), default="Verification Pending", nullable=False, index=True)
    application_status: Mapped[str] = mapped_column(String(30), default="Unknown", nullable=False, index=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    # Semantic search
    embedding = mapped_column(EmbeddingType, nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    embedding_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Monitoring
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    change_logs: Mapped[list["ScholarshipChangeLog"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan", order_by="ScholarshipChangeLog.id.desc()"
    )

    __table_args__ = (
        Index(
            "ix_scholarships_embedding_hnsw", "embedding",
            postgresql_using="hnsw", postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )


class ScholarshipChangeLog(Base):
    __tablename__ = "scholarship_change_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scholarship_id: Mapped[int] = mapped_column(ForeignKey("scholarships.id", ondelete="CASCADE"), index=True)
    actor: Mapped[str] = mapped_column(String(50), nullable=False)  # admin | collector | seed
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    changes: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    scholarship: Mapped[Scholarship] = relationship(back_populates="change_logs")


class ScholarshipCandidate(Base):
    """A programme discovered by the collector. Never public until an admin approves it."""

    __tablename__ = "scholarship_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # erasmus_catalogue | hec_listing | ...
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # provider, country, degree_levels, ...
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)  # pending|approved|rejected
    duplicate_of_id: Mapped[int | None] = mapped_column(ForeignKey("scholarships.id", ondelete="SET NULL"), nullable=True)
    scholarship_id: Mapped[int | None] = mapped_column(ForeignKey("scholarships.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ScholarshipReviewItem(Base):
    __tablename__ = "scholarship_review_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scholarship_id: Mapped[int | None] = mapped_column(ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=True, index=True)
    # content_changed | unreachable | suspicious_content | link_not_official | deadline_change |
    # duplicate | unverified_details | data_conflict
    kind: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False, index=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ScholarshipSyncLog(Base):
    __tablename__ = "scholarship_sync_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trigger: Mapped[str] = mapped_column(String(20), nullable=False)
    checked: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    changed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status_updates: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    candidates_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    review_items_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # running | success | partial | failed
    log: Mapped[list | None] = mapped_column(JSON, nullable=True)  # per-source messages/errors
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
