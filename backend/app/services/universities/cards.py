"""Summary card for the universities list, including derived verification statuses."""

from app.models.university import University
from app.schemas.university import UniversityCardResponse

# Shown when a university has no HEC verification date on record.
NOT_VERIFIED = "Not verified yet"


def build_card(u: University) -> UniversityCardResponse:
    programs = u.programs
    sample_program_names = [p.name for p in programs]

    # Determine verification statuses
    hec_status = u.hec_recognition_status or "Recognized"

    accred_status = "Verified"
    if u.accreditations:
        has_accredited = any(a.status.lower() in ["accredited", "verified"] for a in u.accreditations)
        accred_status = "Verified" if has_accredited else "Pending Verification"
    elif "not" in hec_status.lower() or "fake" in hec_status.lower():
        accred_status = "Not Accredited"
    elif "process" in hec_status.lower():
        accred_status = "In Review"

    policy_status = "Available"
    if "not" in hec_status.lower() or "fake" in hec_status.lower():
        policy_status = "Admissions Prohibited"
    elif u.admission_policies or any(p.admission_policy for p in programs):
        policy_status = "Available"
    elif u.admission_portal_url or u.website:
        policy_status = "Portal Linked"

    last_verified_str = NOT_VERIFIED
    if u.hec_last_verified:
        last_verified_str = u.hec_last_verified.strftime("%d %B %Y")

    # Determine latest closing merit
    merit_val = float(u.latest_closing_merit) if u.latest_closing_merit is not None else None
    if merit_val is None and programs:
        first_merit = next((p.last_closing_merit for p in programs if p.last_closing_merit is not None), None)
        if first_merit is not None:
            merit_val = float(first_merit)

    # Determine admission deadline
    deadline_str = u.admission_closing_date_str
    if not deadline_str and u.admission_closing_date:
        deadline_str = u.admission_closing_date.strftime("%d %B %Y")
    if not deadline_str:
        deadline_str = "Admissions Banned" if ("not" in hec_status.lower() or "fake" in hec_status.lower()) else "Open / Check Portal"

    return UniversityCardResponse(
        id=u.id,
        name=u.name,
        sector=u.sector,
        province=u.province,
        city=u.city,
        website=u.website,
        admission_portal_url=u.admission_portal_url,
        hec_recognition_status=hec_status,
        hec_last_verified=u.hec_last_verified,
        hec_advisory_note=u.hec_advisory_note,
        program_accreditation_status=accred_status,
        admission_policy_status=policy_status,
        programs_count=len(programs),
        sample_programs=sample_program_names[:3],
        last_verified_display=last_verified_str,
        latest_closing_merit=merit_val,
        admission_closing_date=deadline_str,
        hostel_charges=u.hostel_charges,
        hostel_portal_url=u.hostel_portal_url,
        route_charges=u.route_charges,
        route_portal_url=u.route_portal_url,
    )
