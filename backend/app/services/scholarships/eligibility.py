"""Explainable rule-based eligibility for scholarships.

Decisions use only explicit criteria published by the provider (stored in `eligibility_rules`).
Semantic similarity is used for ONE rule only — deciding whether the student's field falls inside a
scholarship's listed fields — and even there a weak match yields "unknown", never a rejection.

Rule keys (all optional):
  nationalities [str], provinces [str], min_cgpa (4.0 scale), alt_min_percentage, min_percentage,
  min_education_years, max_age, min_age, max_age_by_level {level: age}, ielts_min, toefl_min,
  gre_min_total, min_work_experience_years, requires_research_experience, requires_financial_need,
  max_monthly_family_income, fields [str], excluded_fields [str], manual [str]
"""

from collections.abc import Callable

from app.services.schemes.eligibility import CheckItem, EligibilityResult, summarise

RULE_KEYS = {
    "nationalities", "provinces", "min_cgpa", "alt_min_percentage", "min_percentage", "min_education_years",
    "max_age", "min_age", "max_age_by_level", "ielts_min", "toefl_min", "gre_min_total",
    "min_work_experience_years", "requires_research_experience", "requires_financial_need",
    "max_monthly_family_income", "fields", "excluded_fields", "manual",
}

EDUCATION_YEARS = {"matric": 10, "intermediate": 12, "bachelors_2yr": 14, "bachelors": 16, "masters": 16,
                   "mphil": 18, "phd": 21}
LEVEL_LABELS = {"bachelors": "Bachelor's", "masters": "Master's", "phd": "PhD", "postdoc": "Postdoctoral",
                "research": "Research", "short_course": "Short course"}

FIELD_MATCH = 0.62   # normalised similarity at/above which a field counts as within the listed fields
FIELD_EXCLUDE = 0.80  # normalised similarity at/above which a field counts as an excluded field

FieldSimilarity = Callable[[str, str], float]  # (student_field, listed_field) -> 0..1


def _cgpa_on_4(profile: dict) -> float | None:
    cgpa = profile.get("cgpa")
    if cgpa is None:
        return None
    scale = profile.get("cgpa_scale") or 4.0
    return round(cgpa / scale * 4.0, 2)


def _education_years(profile: dict) -> int | None:
    if profile.get("education_years"):
        return profile["education_years"]
    return EDUCATION_YEARS.get(profile.get("current_education") or "")


def evaluate(degree_levels: list[str], rules: dict | None, profile: dict,
             field_similarity: FieldSimilarity | None = None) -> EligibilityResult:
    rules = rules or {}
    items: list[CheckItem] = []
    add = lambda *a: items.append(CheckItem(*a))  # noqa: E731

    # --- Degree level sought ---
    desired = profile.get("desired_degree")
    offered = ", ".join(LEVEL_LABELS.get(d, d) for d in degree_levels)
    if not desired:
        add("Degree level", offered, "Not provided", "unknown", "Tell us which degree you want to pursue.")
    elif desired in degree_levels:
        add("Degree level", offered, LEVEL_LABELS.get(desired, desired), "met", "")
    else:
        add("Degree level", offered, LEVEL_LABELS.get(desired, desired), "not_met",
            "This scholarship does not fund the degree level you want.")

    # --- Nationality / province ---
    if rules.get("nationalities"):
        allowed = rules["nationalities"]
        nat = profile.get("nationality")
        if not nat:
            add("Nationality", " / ".join(allowed), "Not provided", "unknown", "")
        elif nat.lower() in {a.lower() for a in allowed}:
            add("Nationality", " / ".join(allowed), nat, "met", "")
        else:
            add("Nationality", " / ".join(allowed), nat, "not_met", "Restricted to the listed nationalities.")
    if rules.get("provinces"):
        allowed = rules["provinces"]
        prov = profile.get("province")
        if not prov:
            add("Province / domicile", ", ".join(allowed), "Not provided", "unknown", "")
        elif prov.lower() in {a.lower() for a in allowed}:
            add("Province / domicile", ", ".join(allowed), prov, "met", "")
        else:
            add("Province / domicile", ", ".join(allowed), prov, "not_met", "Reserved for students from the listed regions.")

    # --- Prior education ---
    if rules.get("min_education_years"):
        need = rules["min_education_years"]
        have = _education_years(profile)
        if have is None:
            add("Prior education", f"At least {need} years of education", "Not provided", "unknown", "")
        elif have >= need:
            add("Prior education", f"At least {need} years of education", f"{have} years", "met", "")
        else:
            add("Prior education", f"At least {need} years of education", f"{have} years", "not_met",
                "You need a higher completed qualification first.")

    # --- Grades ---
    if rules.get("min_cgpa") is not None:
        need = rules["min_cgpa"]
        alt = rules.get("alt_min_percentage")
        required = f"CGPA {need}/4.0" + (f" or {alt}%" if alt else "")
        cgpa = _cgpa_on_4(profile)
        pct = profile.get("percentage")
        if cgpa is not None and cgpa >= need:
            add("Academic grades", required, f"CGPA {cgpa}/4.0", "met", "")
        elif alt and pct is not None and pct >= alt:
            add("Academic grades", required, f"{pct}%", "met", "")
        elif cgpa is not None:
            add("Academic grades", required, f"CGPA {cgpa}/4.0", "not_met", "Below the published minimum.")
        elif pct is not None:
            add("Academic grades", required, f"{pct}%", "unknown",
                "Only CGPA is published; there is no official percentage conversion. Confirm with the provider.")
        else:
            add("Academic grades", required, "Not provided", "unknown", "Add your CGPA or percentage.")
    elif rules.get("min_percentage") is not None:
        need = rules["min_percentage"]
        pct = profile.get("percentage")
        if pct is None:
            add("Academic grades", f"At least {need}%", "Not provided", "unknown",
                "Add your percentage (grade average) from your latest qualification.")
        elif pct >= need:
            add("Academic grades", f"At least {need}%", f"{pct}%", "met", "")
        else:
            add("Academic grades", f"At least {need}%", f"{pct}%", "not_met", "Below the published minimum.")

    # --- Age ---
    max_age = rules.get("max_age")
    by_level = rules.get("max_age_by_level") or {}
    if desired and desired in by_level:
        max_age = by_level[desired]
    if max_age is not None or rules.get("min_age") is not None:
        lo, hi = rules.get("min_age"), max_age
        required = f"{lo}–{hi} years" if lo and hi else (f"Up to {hi} years" if hi else f"At least {lo} years")
        age = profile.get("age")
        if age is None:
            add("Age", required, "Not provided", "unknown", "")
        elif (hi is not None and age > hi) or (lo is not None and age < lo):
            add("Age", required, f"{age} years", "not_met", "Outside the published age limit.")
        else:
            add("Age", required, f"{age} years", "met", "")

    # --- English tests ---
    ielts_min, toefl_min = rules.get("ielts_min"), rules.get("toefl_min")
    if ielts_min or toefl_min:
        required = " or ".join(x for x in (f"IELTS {ielts_min}" if ielts_min else "", f"TOEFL iBT {toefl_min}" if toefl_min else "") if x)
        ielts, toefl = profile.get("ielts"), profile.get("toefl")
        if (ielts_min and ielts is not None and ielts >= ielts_min) or (toefl_min and toefl is not None and toefl >= toefl_min):
            add("English proficiency", required, f"IELTS {ielts}" if ielts is not None else f"TOEFL {toefl}", "met", "")
        elif ielts is None and toefl is None:
            add("English proficiency", required, "Not provided", "unknown", "Add your IELTS/TOEFL score if you have one.")
        else:
            add("English proficiency", required, f"IELTS {ielts}" if ielts is not None else f"TOEFL {toefl}", "not_met",
                "Below the published minimum score.")

    if rules.get("gre_min_total"):
        need = rules["gre_min_total"]
        gre = profile.get("gre_total")
        if gre is None:
            add("GRE", f"Total {need}+", "Not provided", "unknown", "")
        else:
            add("GRE", f"Total {need}+", str(gre), "met" if gre >= need else "not_met", "")

    # --- Experience ---
    if rules.get("min_work_experience_years"):
        need = rules["min_work_experience_years"]
        have = profile.get("work_experience_years")
        if have is None:
            add("Work experience", f"{need}+ years", "Not provided", "unknown", "")
        else:
            add("Work experience", f"{need}+ years", f"{have} years", "met" if have >= need else "not_met", "")
    if rules.get("requires_research_experience"):
        has = profile.get("has_research_experience")
        add("Research experience", "Research experience / publications",
            "Not provided" if has is None else ("Yes" if has else "No"),
            "unknown" if has is None else ("met" if has else "not_met"), "")

    # --- Financial need ---
    if rules.get("requires_financial_need"):
        need = profile.get("financial_need")
        add("Financial need", "Unable to fund studies without support",
            "Not provided" if need is None else ("Yes" if need else "No"),
            "unknown" if need is None else ("met" if need else "not_met"), "")
    if rules.get("max_monthly_family_income") is not None:
        cap = rules["max_monthly_family_income"]
        inc = profile.get("monthly_family_income")
        if inc is None:
            add("Family income", f"Below Rs. {cap:,}/month", "Not provided", "unknown", "")
        else:
            add("Family income", f"Below Rs. {cap:,}/month", f"Rs. {inc:,}", "met" if inc < cap else "not_met", "")

    # --- Academic field (semantic, explained) ---
    student_field = profile.get("field_of_study")
    fields, excluded = rules.get("fields") or [], rules.get("excluded_fields") or []
    if (fields or excluded) and not student_field:
        add("Academic field", ", ".join(fields) or f"All except {', '.join(excluded)}", "Not provided", "unknown", "")
    elif student_field and field_similarity:
        hit = max(((field_similarity(student_field, f), f) for f in excluded), default=(0, ""))
        sf = student_field.strip().lower()
        lexical_exclusion = next((f for f in excluded if sf in f.lower() or f.lower() in sf), None)
        if lexical_exclusion:
            add("Academic field", f"All except {', '.join(excluded)}", student_field, "not_met",
                f"'{student_field}' falls under the excluded field '{lexical_exclusion}'.")
        elif excluded and hit[0] >= FIELD_EXCLUDE:
            # Semantic closeness alone never rejects a student — ask them to confirm instead.
            add("Academic field", f"All except {', '.join(excluded)}", student_field, "unknown",
                f"'{student_field}' may be related to the excluded field '{hit[1]}'. Confirm with the provider.")
        elif fields:
            best = max((field_similarity(student_field, f), f) for f in fields)
            if best[0] >= FIELD_MATCH:
                add("Academic field", ", ".join(fields), student_field, "met",
                    f"'{student_field}' is closely related to '{best[1]}' (semantic match {best[0]:.0%}).")
            else:
                add("Academic field", ", ".join(fields), student_field, "unknown",
                    f"'{student_field}' is not clearly within the listed fields (closest: '{best[1]}'). Confirm with the provider.")
        elif excluded:
            add("Academic field", f"All except {', '.join(excluded)}", student_field, "met", "")

    for text in rules.get("manual") or []:
        add("Confirm with provider", text, "—", "manual", "Checked by the provider during selection.")

    # A degree-level match alone is not enough to call someone "Eligible": every provider has further
    # criteria (grades, language, documents...). When TrustPK holds no other checkable criterion for
    # this scholarship, say so explicitly so the result is "Potentially Eligible", not "Eligible".
    if all(i.criterion == "Degree level" for i in items):
        add("Full eligibility criteria", "Published on the official scholarship page", "—", "manual",
            "TrustPK has not recorded checkable criteria for this scholarship yet. Confirm on the official page.")

    return summarise(items, has_rules=True)
