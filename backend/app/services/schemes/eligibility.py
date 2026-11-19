"""Transparent, rule-based eligibility engine for government schemes.

Each scheme stores `eligibility_rules` (JSON) using the keys documented in RULE_KEYS.
Every rule produces one checklist item with a result of:
  met      - profile satisfies the published criterion
  not_met  - profile clearly fails the published criterion
  unknown  - profile is missing the information needed
  manual   - criterion cannot be machine-checked (e.g. "PMT survey at tehsil office")

Overall result:
  Not Eligible            - at least one rule is not_met
  Eligible                - every rule met and nothing needs manual confirmation
  Potentially Eligible    - nothing failed, but some items are unknown/manual
  Insufficient Information - the scheme has no checkable rules, or the profile matched none of them
"""

from dataclasses import asdict, dataclass, field
from typing import Any

EDUCATION_LEVELS = ["none", "primary", "middle", "matric", "intermediate", "bachelors", "masters", "phd"]
EDUCATION_LABELS = {
    "none": "No formal education",
    "primary": "Primary",
    "middle": "Middle",
    "matric": "Matric / SSC",
    "intermediate": "Intermediate / HSSC",
    "bachelors": "Bachelor's",
    "masters": "Master's",
    "phd": "PhD",
}

RULE_KEYS = {
    "min_age", "max_age", "genders", "max_monthly_income", "max_pmt_score",
    "requires_bisp_beneficiary", "requires_disability", "requires_student",
    "min_education", "professions", "employment_statuses", "min_land_acres",
    "max_land_acres", "marital_statuses", "requires_pregnant_or_child_under_2", "manual",
}

OVERALL_ELIGIBLE = "Eligible"
OVERALL_POTENTIAL = "Potentially Eligible"
OVERALL_NOT = "Not Eligible"
OVERALL_INSUFFICIENT = "Insufficient Information"


@dataclass
class CheckItem:
    criterion: str
    required: str
    user_value: str
    result: str  # met | not_met | unknown | manual
    note: str = ""


@dataclass
class EligibilityResult:
    overall: str
    items: list[CheckItem] = field(default_factory=list)
    matched: int = 0
    unmatched: int = 0
    unknown: int = 0
    manual: int = 0
    score: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def _norm(value: Any) -> str:
    return str(value).strip().lower() if value is not None else ""


def _fmt_list(values: list[str]) -> str:
    return ", ".join(v.replace("_", " ").title() for v in values)


def _bool_rule(items, profile, key, criterion, required_text, yes_note, no_note):
    value = profile.get(key)
    if value is None:
        items.append(CheckItem(criterion, required_text, "Not provided", "unknown", "Add this to your profile to check."))
    elif value:
        items.append(CheckItem(criterion, required_text, "Yes", "met", yes_note))
    else:
        items.append(CheckItem(criterion, required_text, "No", "not_met", no_note))


def evaluate(scheme_region: str, scheme_districts: list[str] | None, rules: dict | None, profile: dict) -> EligibilityResult:
    """Evaluate a profile against a scheme. `profile` keys mirror SchemeProfile in the API schema."""
    rules = rules or {}
    items: list[CheckItem] = []

    # --- Location (always checked) ---
    user_region = profile.get("region")
    user_district = profile.get("district")
    if scheme_region == "Federal" and not scheme_districts:
        items.append(CheckItem("Location", "Anywhere in Pakistan (federal scheme)", user_region or "Not provided", "met",
                               "Federal schemes are open nationwide."))
    elif not user_region:
        items.append(CheckItem("Location", scheme_region, "Not provided", "unknown", "Select your province/region."))
    elif scheme_region != "Federal" and _norm(user_region) != _norm(scheme_region):
        items.append(CheckItem("Location", f"Resident of {scheme_region}", user_region, "not_met",
                               f"This scheme is run by the {scheme_region} government for its residents."))
    else:
        items.append(CheckItem("Location", f"Resident of {scheme_region}", user_region, "met", ""))

    if scheme_districts:
        required = f"Districts: {', '.join(scheme_districts)}"
        if not user_district:
            items.append(CheckItem("District", required, "Not provided", "unknown", "This scheme runs only in selected districts."))
        elif _norm(user_district) in {_norm(d) for d in scheme_districts}:
            items.append(CheckItem("District", required, user_district, "met", ""))
        else:
            items.append(CheckItem("District", required, user_district, "not_met", "Your district is not in the scheme's target list."))

    # --- Age ---
    min_age, max_age = rules.get("min_age"), rules.get("max_age")
    if min_age is not None or max_age is not None:
        if min_age is not None and max_age is not None:
            required = f"{min_age}–{max_age} years"
        elif min_age is not None:
            required = f"{min_age}+ years"
        else:
            required = f"Up to {max_age} years"
        age = profile.get("age")
        if age is None:
            items.append(CheckItem("Age", required, "Not provided", "unknown", "Add your age."))
        elif (min_age is not None and age < min_age) or (max_age is not None and age > max_age):
            items.append(CheckItem("Age", required, f"{age} years", "not_met", "Outside the published age range."))
        else:
            items.append(CheckItem("Age", required, f"{age} years", "met", ""))

    # --- Gender ---
    genders = rules.get("genders")
    if genders:
        gender = profile.get("gender")
        required = _fmt_list(genders)
        if not gender:
            items.append(CheckItem("Gender", required, "Not provided", "unknown", ""))
        elif _norm(gender) in {_norm(g) for g in genders}:
            items.append(CheckItem("Gender", required, gender.title(), "met", ""))
        else:
            items.append(CheckItem("Gender", required, gender.title(), "not_met", f"Open to {required} applicants only."))

    # --- Income ---
    max_income = rules.get("max_monthly_income")
    if max_income is not None:
        income = profile.get("monthly_income")
        required = f"Monthly income below Rs. {max_income:,}"
        if income is None:
            items.append(CheckItem("Income", required, "Not provided", "unknown", "Add your monthly household income."))
        elif income < max_income:
            items.append(CheckItem("Income", required, f"Rs. {income:,}", "met", ""))
        else:
            items.append(CheckItem("Income", required, f"Rs. {income:,}", "not_met", "Income is above the published limit."))

    # --- PMT score (NSER poverty score) ---
    max_pmt = rules.get("max_pmt_score")
    if max_pmt is not None:
        pmt = profile.get("pmt_score")
        required = f"NSER PMT score ≤ {max_pmt}"
        if pmt is None:
            items.append(CheckItem("Poverty score (PMT)", required, "Not provided", "unknown",
                                   "Your PMT score is assigned by the BISP/NSER survey. Check at a BISP tehsil office or via 8171."))
        elif pmt <= max_pmt:
            items.append(CheckItem("Poverty score (PMT)", required, str(pmt), "met", ""))
        else:
            items.append(CheckItem("Poverty score (PMT)", required, str(pmt), "not_met", "PMT score is above the cut-off."))

    if rules.get("requires_bisp_beneficiary"):
        _bool_rule(items, profile, "is_bisp_beneficiary", "BISP beneficiary", "Registered/active BISP beneficiary household",
                   "", "Only BISP beneficiary households can enrol.")
    if rules.get("requires_disability"):
        _bool_rule(items, profile, "has_disability", "Disability", "Person with disability (special CNIC)",
                   "", "This scheme is for persons with disabilities.")
    if rules.get("requires_student"):
        _bool_rule(items, profile, "is_student", "Enrolled student", "Currently enrolled student",
                   "", "Only enrolled students are eligible.")
    if rules.get("requires_pregnant_or_child_under_2"):
        _bool_rule(items, profile, "is_pregnant_or_has_infant", "Mother & child",
                   "Pregnant / lactating, or mother of a child under 2", "", "This scheme supports mothers and infants only.")

    # --- Education ---
    min_edu = rules.get("min_education")
    if min_edu:
        edu = profile.get("education_level")
        required = f"At least {EDUCATION_LABELS.get(min_edu, min_edu)}"
        if not edu or edu not in EDUCATION_LEVELS:
            items.append(CheckItem("Education", required, "Not provided", "unknown", ""))
        elif EDUCATION_LEVELS.index(edu) >= EDUCATION_LEVELS.index(min_edu):
            items.append(CheckItem("Education", required, EDUCATION_LABELS[edu], "met", ""))
        else:
            items.append(CheckItem("Education", required, EDUCATION_LABELS[edu], "not_met", "Below the minimum education level."))

    # --- Profession / employment / marital status (any-of lists) ---
    for key, label, profile_key in (
        ("professions", "Profession", "profession"),
        ("employment_statuses", "Employment", "employment_status"),
        ("marital_statuses", "Marital status", "marital_status"),
    ):
        allowed = rules.get(key)
        if not allowed:
            continue
        value = profile.get(profile_key)
        required = _fmt_list(allowed)
        if not value:
            items.append(CheckItem(label, required, "Not provided", "unknown", ""))
        elif _norm(value) in {_norm(a) for a in allowed}:
            items.append(CheckItem(label, required, value.replace("_", " ").title(), "met", ""))
        else:
            items.append(CheckItem(label, required, value.replace("_", " ").title(), "not_met", f"Open to: {required}."))

    # --- Land holding ---
    min_land, max_land = rules.get("min_land_acres"), rules.get("max_land_acres")
    if min_land is not None or max_land is not None:
        land = profile.get("land_acres")
        required = f"{min_land or 0}–{max_land} acres" if max_land is not None else f"At least {min_land} acres"
        if land is None:
            items.append(CheckItem("Land holding", required, "Not provided", "unknown", ""))
        elif (min_land is not None and land < min_land) or (max_land is not None and land > max_land):
            items.append(CheckItem("Land holding", required, f"{land} acres", "not_met", ""))
        else:
            items.append(CheckItem("Land holding", required, f"{land} acres", "met", ""))

    # --- Criteria that need a human/official check ---
    for text in rules.get("manual") or []:
        items.append(CheckItem("Confirm with department", text, "—", "manual", "Verified by the department during application."))

    return _summarise(items, has_rules=bool(set(rules) & RULE_KEYS) or bool(scheme_districts))


def _summarise(items: list[CheckItem], has_rules: bool) -> EligibilityResult:
    counts = {r: sum(1 for i in items if i.result == r) for r in ("met", "not_met", "unknown", "manual")}
    if counts["not_met"]:
        overall = OVERALL_NOT
    elif not has_rules:
        overall = OVERALL_INSUFFICIENT
    elif counts["unknown"] and counts["met"] <= 1:
        # Only the location matched; we know too little about the person.
        overall = OVERALL_INSUFFICIENT
    elif counts["unknown"] or counts["manual"]:
        overall = OVERALL_POTENTIAL
    else:
        overall = OVERALL_ELIGIBLE

    checkable = counts["met"] + counts["not_met"] + counts["unknown"]
    base = {OVERALL_ELIGIBLE: 100, OVERALL_POTENTIAL: 60, OVERALL_INSUFFICIENT: 25, OVERALL_NOT: 0}[overall]
    match_ratio = counts["met"] / checkable if checkable else 0
    # Reward schemes that matched specific criteria (not just "you live in Pakistan"), so targeted
    # schemes outrank generic ones with nothing to check.
    specific_met = sum(1 for i in items if i.result == "met" and i.criterion != "Location")
    return EligibilityResult(
        overall=overall,
        items=items,
        matched=counts["met"],
        unmatched=counts["not_met"],
        unknown=counts["unknown"],
        manual=counts["manual"],
        score=round(base + 20 * match_ratio + 5 * min(specific_met, 4), 2),
    )


summarise = _summarise  # shared with the scholarships eligibility engine


def rank_score(result: EligibilityResult, application_status: str, program_status: str, days_remaining: int | None) -> float:
    """Ranking used for personalised recommendations (higher is better)."""
    score = result.score
    score += {"Open": 10, "Rolling": 6, "Unknown": 0, "Closed": -15}.get(application_status, 0)
    if program_status == "Active":
        score += 5
    if days_remaining is not None and 0 <= days_remaining <= 14:
        score += 3  # surface deadlines that are close
    return round(score, 2)
