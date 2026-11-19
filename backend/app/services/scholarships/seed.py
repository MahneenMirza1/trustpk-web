"""Idempotent loader for the verified scholarship seed dataset."""

import logging
from datetime import datetime, time, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.scholarships_seed import SCHOLARSHIPS, VERIFIED_ON
from app.models.scholarship import Scholarship, ScholarshipChangeLog, ScholarshipReviewItem
from app.services.scholarships.status import compute_statuses

logger = logging.getLogger(__name__)

_EXCLUDE = {"verified", "review"}


def denormalise_rules(data: dict) -> dict:
    """Copy filterable values out of eligibility_rules into columns."""
    rules = data.get("eligibility_rules") or {}
    by_level = rules.get("max_age_by_level") or {}
    max_age = rules.get("max_age")
    if by_level:
        max_age = max([max_age or 0, *by_level.values()])
    data["min_cgpa"] = rules.get("min_cgpa")
    data["min_percentage"] = rules.get("min_percentage") or rules.get("alt_min_percentage")
    data["ielts_min"] = rules.get("ielts_min")
    data["max_age"] = max_age or None
    return data


def seed_scholarships(db: Session) -> dict:
    existing = set(db.scalars(select(Scholarship.slug)).all())
    verified_at = datetime.combine(VERIFIED_ON, time(12, 0), tzinfo=timezone.utc)
    added = 0
    for record in SCHOLARSHIPS:
        if record["slug"] in existing:
            continue
        data = denormalise_rules({k: v for k, v in record.items() if k not in _EXCLUDE})
        status = compute_statuses(data["program_status"], data["application_status"], data["opening_date"],
                                  data["deadline"], None)
        data["program_status"], data["application_status"] = status.program_status, status.application_status
        s = Scholarship(**data, last_verified_at=verified_at if record["verified"] else None)
        db.add(s)
        db.flush()
        db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="seed", action="created", evidence_url=s.source_url,
                                    note=record["verification_notes"]))
        if not record["verified"]:
            db.add(ScholarshipReviewItem(
                scholarship_id=s.id, kind="unverified_details", severity="low", source_url=s.official_url,
                message="Official page confirmed but eligibility, funding and dates are unverified. Complete them from "
                        "the official page and mark the scholarship verified."))
        for item in record["review"]:
            db.add(ScholarshipReviewItem(scholarship_id=s.id, kind=item["kind"], severity=item.get("severity", "medium"),
                                         message=item["message"], source_url=item.get("source_url", s.official_url)))
        added += 1
    db.commit()
    if added:
        logger.info("Seeded %d scholarships.", added)
    return {"added": added, "total_seed_records": len(SCHOLARSHIPS)}
