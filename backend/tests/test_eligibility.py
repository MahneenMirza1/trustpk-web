from app.services.schemes.eligibility import evaluate, rank_score

KAFAALAT_RULES = {"max_pmt_score": 32, "manual": ["NSER survey completed."]}


def _items(result):
    return {i.criterion: i.result for i in result.items}


def test_pmt_within_cutoff_is_potentially_eligible_due_to_manual_step():
    r = evaluate("Federal", None, KAFAALAT_RULES, {"region": "Sindh", "pmt_score": 20})
    assert r.overall == "Potentially Eligible"
    assert _items(r)["Poverty score (PMT)"] == "met"


def test_pmt_above_cutoff_is_not_eligible():
    r = evaluate("Federal", None, KAFAALAT_RULES, {"pmt_score": 45})
    assert r.overall == "Not Eligible"
    assert r.unmatched == 1


def test_missing_profile_data_is_insufficient_information():
    r = evaluate("Federal", None, KAFAALAT_RULES, {})
    assert r.overall == "Insufficient Information"
    assert _items(r)["Poverty score (PMT)"] == "unknown"


def test_regional_scheme_rejects_other_province():
    r = evaluate("Punjab", None, {"requires_disability": True}, {"region": "Sindh", "has_disability": True})
    assert r.overall == "Not Eligible"
    assert _items(r)["Location"] == "not_met"


def test_fully_matched_rules_without_manual_steps_are_eligible():
    rules = {"requires_disability": True, "max_pmt_score": 30}
    r = evaluate("Punjab", None, rules, {"region": "Punjab", "has_disability": True, "pmt_score": 25})
    assert r.overall == "Eligible"
    assert r.matched == 3 and r.unmatched == 0


def test_district_restriction():
    districts = ["Bahawalpur", "Layyah"]
    profile = {"region": "Punjab", "gender": "female"}
    assert evaluate("Punjab", districts, {"genders": ["female"]}, {**profile, "district": "layyah"}).overall == "Eligible"
    assert evaluate("Punjab", districts, {"genders": ["female"]}, {**profile, "district": "Lahore"}).overall == "Not Eligible"


def test_age_income_profession_and_education_rules():
    rules = {"min_age": 51, "max_monthly_income": 35000, "professions": ["artist", "writer"], "min_education": "matric"}
    good = {"region": "Punjab", "age": 60, "monthly_income": 20000, "profession": "writer", "education_level": "bachelors"}
    assert evaluate("Punjab", None, rules, good).overall == "Eligible"
    assert evaluate("Punjab", None, rules, {**good, "age": 40}).overall == "Not Eligible"
    assert evaluate("Punjab", None, rules, {**good, "monthly_income": 35000}).overall == "Not Eligible"  # must be below
    assert evaluate("Punjab", None, rules, {**good, "profession": "farmer"}).overall == "Not Eligible"
    assert evaluate("Punjab", None, rules, {**good, "education_level": "primary"}).overall == "Not Eligible"


def test_scheme_without_rules_is_insufficient_information():
    assert evaluate("Federal", None, None, {"region": "Punjab", "age": 30}).overall == "Insufficient Information"


def test_targeted_scheme_outranks_generic_one():
    profile = {"region": "Punjab", "district": "Layyah", "gender": "female", "is_student": True}
    targeted = evaluate("Punjab", ["Layyah"], {"genders": ["female"], "requires_student": True, "manual": ["Grade 6-10"]}, profile)
    generic = evaluate("Federal", None, {"manual": ["Visit a registration centre."]}, profile)
    assert rank_score(targeted, "Unknown", "Active", None) > rank_score(generic, "Rolling", "Active", None)


def test_ranking_prefers_open_applications():
    r = evaluate("Federal", None, {"min_age": 18}, {"age": 30})
    assert rank_score(r, "Open", "Active", None) > rank_score(r, "Closed", "Active", None)
