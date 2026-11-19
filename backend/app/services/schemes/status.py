"""Date-driven status rules for government schemes.

Rules (deliberately conservative):
- Application status only changes Open -> Closed when a verified closing date passes.
- Program status only changes to Expired when a verified program expiry date passes.
- A closed application window NEVER marks the program as expired.
- Nothing is inferred when dates are missing: statuses stay as last verified.
"""

from dataclasses import dataclass
from datetime import date

CLOSING_SOON_DAYS = 7


@dataclass
class StatusUpdate:
    program_status: str
    application_status: str
    changed_fields: dict


def compute_statuses(
    program_status: str,
    application_status: str,
    opening_date: date | None,
    closing_date: date | None,
    expiry_date: date | None,
    today: date | None = None,
) -> StatusUpdate:
    today = today or date.today()
    new_program = program_status
    new_application = application_status

    if expiry_date and expiry_date < today and program_status != "Expired":
        new_program = "Expired"

    if new_program == "Expired":
        new_application = "Closed"
    elif closing_date and closing_date < today and application_status in ("Open", "Rolling", "Unknown"):
        new_application = "Closed"
    elif (
        opening_date
        and closing_date
        and opening_date <= today <= closing_date
        and application_status in ("Closed", "Unknown")
        and new_program == "Active"
    ):
        # A verified window that includes today is open.
        new_application = "Open"

    changed = {}
    if new_program != program_status:
        changed["program_status"] = [program_status, new_program]
    if new_application != application_status:
        changed["application_status"] = [application_status, new_application]
    return StatusUpdate(new_program, new_application, changed)


def deadline_info(closing_date: date | None, application_status: str, today: date | None = None) -> dict:
    """Countdown details for the UI. Only uses a verified closing date."""
    today = today or date.today()
    if not closing_date:
        return {"days_remaining": None, "deadline_state": "none"}
    days = (closing_date - today).days
    if days < 0 or application_status == "Closed":
        state = "passed"
    elif days <= CLOSING_SOON_DAYS:
        state = "closing_soon"
    else:
        state = "upcoming"
    return {"days_remaining": days, "deadline_state": state}
