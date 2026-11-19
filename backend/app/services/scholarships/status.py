"""Date-driven status rules for scholarships.

- Open -> Closed automatically when the verified deadline passes (the programme stays Active).
- Upcoming -> Open when a verified opening date arrives (and the deadline has not passed).
- Programme -> Expired only when a verified programme end date passes (or an admin sets it).
- Missing dates never trigger a change.
"""

from dataclasses import dataclass
from datetime import date

from app.services.schemes.status import deadline_info  # noqa: F401  (same countdown semantics)


@dataclass
class StatusChange:
    program_status: str
    application_status: str
    changed_fields: dict


def compute_statuses(program_status: str, application_status: str, opening_date: date | None,
                     deadline: date | None, program_end_date: date | None, today: date | None = None) -> StatusChange:
    today = today or date.today()
    prog, app = program_status, application_status

    if program_end_date and program_end_date < today:
        prog = "Expired"
    if prog == "Expired":
        app = "Closed"
    elif deadline and deadline < today:
        if app in ("Open", "Upcoming", "Unknown"):
            app = "Closed"
    elif opening_date and opening_date > today:
        if app in ("Unknown", "Closed"):
            app = "Upcoming"
    elif opening_date and opening_date <= today and app in ("Upcoming", "Unknown", "Closed") and prog == "Active":
        # Window has started; deadline (if any) is today or later.
        if app != "Closed" or deadline:
            app = "Open"

    changed = {}
    if prog != program_status:
        changed["program_status"] = [program_status, prog]
    if app != application_status:
        changed["application_status"] = [application_status, app]
    return StatusChange(prog, app, changed)
