from datetime import date

from app.services.schemes.status import compute_statuses, deadline_info

TODAY = date(2026, 11, 19)


def test_closed_window_does_not_expire_program():
    r = compute_statuses("Active", "Open", date(2026, 10, 1), date(2026, 11, 1), None, TODAY)
    assert r.application_status == "Closed"
    assert r.program_status == "Active"


def test_expiry_date_expires_program_and_closes_applications():
    r = compute_statuses("Active", "Open", None, None, date(2026, 11, 18), TODAY)
    assert (r.program_status, r.application_status) == ("Expired", "Closed")


def test_no_dates_means_no_change():
    assert compute_statuses("Verification Pending", "Unknown", None, None, None, TODAY).changed_fields == {}


def test_verified_window_including_today_opens_applications():
    r = compute_statuses("Active", "Unknown", date(2026, 11, 1), date(2026, 12, 1), None, TODAY)
    assert r.application_status == "Open"


def test_window_does_not_open_for_unverified_programs():
    r = compute_statuses("Verification Pending", "Unknown", date(2026, 11, 1), date(2026, 12, 1), None, TODAY)
    assert r.application_status == "Unknown"


def test_deadline_info_states():
    assert deadline_info(None, "Open", TODAY) == {"days_remaining": None, "deadline_state": "none"}
    assert deadline_info(date(2026, 11, 22), "Open", TODAY)["deadline_state"] == "closing_soon"
    assert deadline_info(date(2026, 12, 30), "Open", TODAY)["deadline_state"] == "upcoming"
    assert deadline_info(date(2026, 11, 1), "Closed", TODAY)["deadline_state"] == "passed"
