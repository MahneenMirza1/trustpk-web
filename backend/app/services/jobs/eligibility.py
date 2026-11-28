"""Rule-based check of a candidate profile against a government job advertisement.

Only published, machine-checkable criteria (age, gender, domicile) can fail a candidate; academic
qualifications always need the candidate to confirm against the official advertisement.
"""

from app.models.government_job import GovernmentJob
from app.schemas.government_job import EligibilityCheckRequest, EligibilityCheckResult, EligibilityCriteriaCheck


def evaluate_job_eligibility(job: GovernmentJob, req: EligibilityCheckRequest) -> EligibilityCheckResult:
    checks: list[EligibilityCriteriaCheck] = []
    overall_eligible = True

    # 1. Age Check
    if job.age_min is not None or job.age_max is not None:
        user_age = req.age
        req_age_text = ""
        if job.age_min and job.age_max:
            req_age_text = f"{job.age_min} to {job.age_max} years"
        elif job.age_min:
            req_age_text = f"Minimum {job.age_min} years"
        elif job.age_max:
            req_age_text = f"Maximum {job.age_max} years"

        if user_age is not None:
            is_age_valid = True
            notes = "Age meets the published criteria."
            if job.age_min and user_age < job.age_min:
                is_age_valid = False
                notes = f"Your age ({user_age}) is below the required minimum of {job.age_min} years."
            elif job.age_max and user_age > job.age_max:
                is_age_valid = False
                notes = f"Your age ({user_age}) exceeds the required maximum of {job.age_max} years (check ad for government age relaxations)."

            if not is_age_valid:
                overall_eligible = False
            checks.append(EligibilityCriteriaCheck(
                criterion="Age Limit",
                required=req_age_text,
                user_value=f"{user_age} years",
                is_eligible=is_age_valid,
                notes=notes,
            ))
        else:
            checks.append(EligibilityCriteriaCheck(
                criterion="Age Limit",
                required=req_age_text,
                user_value="Not provided",
                is_eligible=None,
                notes="Provide your age to verify against age limits.",
            ))

    # 2. Gender Check
    if job.gender and "male / female" not in job.gender.lower() and "any" not in job.gender.lower():
        req_gender = job.gender.strip()
        user_gender = req.gender.strip() if req.gender else None
        if user_gender:
            matches = req_gender.lower() in user_gender.lower() or user_gender.lower() in req_gender.lower()
            if not matches:
                overall_eligible = False
            checks.append(EligibilityCriteriaCheck(
                criterion="Gender Eligibility",
                required=req_gender,
                user_value=user_gender,
                is_eligible=matches,
                notes="Eligible" if matches else f"This post is reserved for {req_gender} candidates.",
            ))
        else:
            checks.append(EligibilityCriteriaCheck(
                criterion="Gender Eligibility",
                required=req_gender,
                user_value="Not provided",
                is_eligible=None,
                notes=f"Post specifies: {req_gender}.",
            ))

    # 3. Domicile / Province Check
    if job.province and job.province != "All Pakistan":
        req_prov = job.province
        user_prov = req.province
        if user_prov:
            is_domicile_valid = req_prov.lower() in user_prov.lower() or user_prov.lower() in req_prov.lower() or user_prov == "All Pakistan"
            if not is_domicile_valid:
                overall_eligible = False
            checks.append(EligibilityCriteriaCheck(
                criterion="Domicile Requirement",
                required=f"{req_prov} domicile",
                user_value=user_prov,
                is_eligible=is_domicile_valid,
                notes="Domicile matches the advertised provincial quota." if is_domicile_valid else f"Advertised exclusively for {req_prov} domicile holders.",
            ))
        else:
            checks.append(EligibilityCriteriaCheck(
                criterion="Domicile Requirement",
                required=f"{req_prov} domicile",
                user_value="Not provided",
                is_eligible=None,
                notes="Provide your domicile province to confirm quota eligibility.",
            ))
    else:
        checks.append(EligibilityCriteriaCheck(
            criterion="Domicile Requirement",
            required="All Pakistan / Open Merit & Provincial Quota",
            user_value=req.province or "Not provided",
            is_eligible=True,
            notes="Open to candidates from all provinces across Pakistan.",
        ))

    # 4. Qualification Check
    if job.qualification:
        user_qual = req.qualification or ""
        user_major = req.degree_major or ""
        user_qual_combined = f"{user_qual} {user_major}".strip()

        if user_qual_combined:
            checks.append(EligibilityCriteriaCheck(
                criterion="Academic Qualification",
                required=job.qualification[:120] + ("..." if len(job.qualification) > 120 else ""),
                user_value=user_qual_combined,
                is_eligible=None,  # academic degrees require candidate verification against syllabus
                notes="Please review the detailed official syllabus/advertisement to ensure your major and degree awarding university are accepted.",
            ))
        else:
            checks.append(EligibilityCriteriaCheck(
                criterion="Academic Qualification",
                required=job.qualification[:120] + ("..." if len(job.qualification) > 120 else ""),
                user_value="Not provided",
                is_eligible=None,
                notes="Check your degree title and accreditation against official advertisement criteria.",
            ))

    # Determine overall status
    if not overall_eligible:
        overall_status = "May Not Meet Requirements"
    elif all(c.is_eligible is True for c in checks if c.is_eligible is not None):
        overall_status = "Likely Eligible"
    else:
        overall_status = "Information Needed"

    return EligibilityCheckResult(
        job_id=job.id,
        job_title=job.title,
        overall_status=overall_status,
        criteria_checks=checks,
        official_advertisement_url=job.official_advertisement_url,
        official_application_url=job.official_application_url,
    )
