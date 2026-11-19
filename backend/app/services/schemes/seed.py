"""Idempotent loader for the verified scheme seed dataset."""

import logging
from datetime import datetime, time, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.schemes_seed import SCHEMES, VERIFIED_ON
from app.models.government_scheme import GovernmentScheme, SchemeChangeLog, SchemeReviewItem

logger = logging.getLogger(__name__)

_MODEL_FIELDS = {
    "slug", "name", "region", "districts", "category", "department", "short_description", "description",
    "benefits", "eligibility_criteria", "eligibility_rules", "required_documents", "application_process",
    "official_url", "apply_url", "helpline", "program_status", "application_status", "verification_notes",
}


def seed_schemes(db: Session) -> dict:
    """Insert seed schemes that do not exist yet (matched by slug). Existing rows are never overwritten,
    so admin edits survive restarts."""
    existing = set(db.scalars(select(GovernmentScheme.slug)).all())
    verified_at = datetime.combine(VERIFIED_ON, time(12, 0), tzinfo=timezone.utc)
    added = 0

    for record in SCHEMES:
        if record["slug"] in existing:
            continue
        scheme = GovernmentScheme(**{k: v for k, v in record.items() if k in _MODEL_FIELDS})
        scheme.last_verified_at = verified_at if record.get("verified") else None
        scheme.is_demo = False
        db.add(scheme)
        db.flush()

        db.add(SchemeChangeLog(scheme_id=scheme.id, actor="seed", action="created",
                               note="Loaded from verified seed dataset." if record.get("verified")
                               else "Loaded as Verification Pending (official portal confirmed, details unverified)."))
        if not record.get("verified"):
            db.add(SchemeReviewItem(
                scheme_id=scheme.id, kind="unverified_details", severity="low", source_url=scheme.official_url,
                message="Official portal confirmed, but benefits/eligibility/dates have not been verified. "
                        "Fill them in from the official page and mark the scheme verified.",
            ))
        for item in record.get("review", []):
            db.add(SchemeReviewItem(scheme_id=scheme.id, kind=item["kind"], severity=item.get("severity", "medium"),
                                    message=item["message"], source_url=item.get("source_url", scheme.official_url)))
        added += 1

    db.commit()
    if added:
        logger.info("Seeded %d government schemes.", added)
    return {"added": added, "total_seed_records": len(SCHEMES)}
