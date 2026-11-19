"""Government Schemes module models.

Program status (is the scheme itself running?) is stored separately from
application status (is the application window open?). A closed application
window never implies the program has ended.
"""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

PROGRAM_STATUSES = ["Active", "Suspended", "Expired", "Verification Pending"]
APPLICATION_STATUSES = ["Open", "Closed", "Rolling", "Unknown"]


class GovernmentScheme(Base):
    """A federal or regional government scheme sourced from an official portal."""

    __tablename__ = "government_schemes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Federal | Punjab | Sindh | Khyber Pakhtunkhwa | Balochistan |
    # Islamabad Capital Territory | Azad Jammu & Kashmir | Gilgit-Baltistan
    region: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # Districts the scheme is limited to; null/empty means the whole region.
    districts: Mapped[list | None] = mapped_column(JSON, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    department: Mapped[str] = mapped_column(String(255), nullable=False)

    short_description: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    benefits: Mapped[list | None] = mapped_column(JSON, nullable=True)
    eligibility_criteria: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # Machine-checkable rules used by the eligibility engine (see services/schemes/eligibility.py)
    eligibility_rules: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    required_documents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    application_process: Mapped[list | None] = mapped_column(JSON, nullable=True)

    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    apply_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    helpline: Mapped[str | None] = mapped_column(String(100), nullable=True)

    opening_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    closing_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    program_status: Mapped[str] = mapped_column(String(40), default="Verification Pending", nullable=False, index=True)
    application_status: Mapped[str] = mapped_column(String(40), default="Unknown", nullable=False, index=True)

    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    # Monitoring state
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    change_logs: Mapped[list["SchemeChangeLog"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan", order_by="SchemeChangeLog.id.desc()"
    )


class SchemeChangeLog(Base):
    """Audit trail for every change to a scheme (admin edit, verification, auto-update)."""

    __tablename__ = "scheme_change_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scheme_id: Mapped[int] = mapped_column(ForeignKey("government_schemes.id", ondelete="CASCADE"), index=True)
    actor: Mapped[str] = mapped_column(String(50), nullable=False)  # admin | monitor | seed
    action: Mapped[str] = mapped_column(String(50), nullable=False)  # created | updated | verified | deactivated | ...
    changes: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {field: [old, new]}
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    scheme: Mapped[GovernmentScheme] = relationship(back_populates="change_logs")


class SchemeReviewItem(Base):
    """Uncertain information the monitor (or seed) could not resolve on its own."""

    __tablename__ = "scheme_review_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scheme_id: Mapped[int | None] = mapped_column(
        ForeignKey("government_schemes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # content_changed | unreachable | suspicious_content | domain_not_official |
    # status_keyword | discovered_scheme | data_conflict
    kind: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)  # low | medium | high
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False, index=True)  # open | resolved | dismissed
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SchemeSyncLog(Base):
    """One run of the weekly verification agent."""

    __tablename__ = "scheme_sync_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trigger: Mapped[str] = mapped_column(String(20), nullable=False)  # scheduled | manual
    schemes_checked: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    schemes_changed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status_updates: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    review_items_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    discovered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # success | partial | failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
