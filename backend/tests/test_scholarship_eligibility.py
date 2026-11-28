"""Eligibility boundaries for the scholarship rule engine."""

from datetime import date

import pytest

from app.services.scholarships.eligibility import evaluate
from app.services.scholarships.status import compute_statuses


def fake_sim(a: str, b: str) -> float:
    related = {("zoology", "life sciences"), ("genetics", "life sciences"), ("public health", "clinical medicine")}
    return 0.9 if (a.lower(), b.lower()) in related else 0.1


def _results(r):
    return {i.criterion: i.result for i in r.items}


HEC_RULES = {"min_cgpa": 3.0, "alt_min_percentage": 60, "max_age_by_level": {"masters": 30, "phd": 35}}


@pytest.mark.parametrize("cgpa,expected", [(3.0, "met"), (2.99, "not_met"), (3.8, "met")])
def test_cgpa_boundary(cgpa, expected):
    r = evaluate(["masters"], HEC_RULES, {"desired_degree": "masters", "cgpa": cgpa, "age": 25})
    assert _results(r)["Academic grades"] == expected


def test_cgpa_on_other_scale_is_normalised():
    # 3.8/5.0 -> 3.04/4.0 (meets 3.0); 3.7/5.0 -> 2.96/4.0 (does not)
    ok = evaluate(["masters"], {"min_cgpa": 3.0}, {"desired_degree": "masters", "cgpa": 3.8, "cgpa_scale": 5.0})
    low = evaluate(["masters"], {"min_cgpa": 3.0}, {"desired_degree": "masters", "cgpa": 3.7, "cgpa_scale": 5.0})
    assert _results(ok)["Academic grades"] == "met"
    assert _results(low)["Academic grades"] == "not_met"


def test_first_division_percentage_alternative():
    r = evaluate(["masters"], HEC_RULES, {"desired_degree": "masters", "cgpa": 2.5, "percentage": 65})
    assert _results(r)["Academic grades"] == "met"


def test_percentage_only_against_cgpa_rule_is_unknown_not_rejected():
    r = evaluate(["masters"], {"min_cgpa": 3.0}, {"desired_degree": "masters", "percentage": 55})
    assert _results(r)["Academic grades"] == "unknown"


@pytest.mark.parametrize("age,level,expected", [(30, "masters", "met"), (31, "masters", "not_met"), (35, "phd", "met"), (36, "phd", "not_met")])
def test_age_limit_depends_on_degree_level(age, level, expected):
    r = evaluate(["masters", "phd"], HEC_RULES, {"desired_degree": level, "age": age})
    assert _results(r)["Age"] == expected


def test_wrong_degree_level_is_not_eligible():
    r = evaluate(["masters"], None, {"desired_degree": "phd"})
    assert r.overall == "Not Eligible"


@pytest.mark.parametrize("ielts,expected", [(6.5, "met"), (6.0, "not_met"), (None, "unknown")])
def test_ielts_boundary(ielts, expected):
    r = evaluate(["masters"], {"ielts_min": 6.5}, {"desired_degree": "masters", "ielts": ielts})
    assert _results(r)["English proficiency"] == expected


def test_semantic_field_match_is_explained():
    r = evaluate(["phd"], {"fields": ["Life Sciences"]}, {"desired_degree": "phd", "field_of_study": "Zoology"}, fake_sim)
    item = next(i for i in r.items if i.criterion == "Academic field")
    assert item.result == "met" and "Life Sciences" in item.note


def test_unrelated_field_is_unknown_not_rejected():
    r = evaluate(["phd"], {"fields": ["Life Sciences"]}, {"desired_degree": "phd", "field_of_study": "Economics"}, fake_sim)
    assert _results(r)["Academic field"] == "unknown"


def test_excluded_field_rejects_only_on_lexical_match():
    rules = {"excluded_fields": ["Clinical medicine"]}
    exact = evaluate(["masters"], rules, {"desired_degree": "masters", "field_of_study": "Clinical Medicine"}, fake_sim)
    related = evaluate(["masters"], rules, {"desired_degree": "masters", "field_of_study": "Public Health"}, fake_sim)
    assert _results(exact)["Academic field"] == "not_met"
    assert _results(related)["Academic field"] == "unknown"


def test_overall_outcomes():
    rules = {"min_cgpa": 3.0, "max_age": 35, "nationalities": ["Pakistan"]}
    full = {"desired_degree": "masters", "cgpa": 3.5, "age": 28, "nationality": "Pakistan"}
    assert evaluate(["masters"], rules, full).overall == "Eligible"
    assert evaluate(["masters"], {**rules, "manual": ["Nomination needed"]}, full).overall == "Potentially Eligible"
    assert evaluate(["masters"], rules, {"desired_degree": "masters"}).overall == "Insufficient Information"
    assert evaluate(["masters"], rules, {**full, "nationality": "India"}).overall == "Not Eligible"


def test_work_experience_and_financial_need():
    rules = {"min_work_experience_years": 2, "requires_financial_need": True}
    r = evaluate(["masters"], rules, {"desired_degree": "masters", "work_experience_years": 1.5, "financial_need": True})
    assert _results(r)["Work experience"] == "not_met" and _results(r)["Financial need"] == "met"


TODAY = date(2026, 11, 19)


def test_deadline_passing_closes_window_but_programme_stays_active():
    r = compute_statuses("Active", "Open", date(2026, 10, 1), date(2026, 11, 18), None, TODAY)
    assert (r.program_status, r.application_status) == ("Active", "Closed")


def test_future_opening_marks_upcoming_and_then_opens():
    assert compute_statuses("Active", "Unknown", date(2027, 3, 15), None, None, TODAY).application_status == "Upcoming"
    assert compute_statuses("Active", "Upcoming", date(2026, 11, 15), date(2027, 2, 23), None, TODAY).application_status == "Open"


def test_programme_end_date_expires_programme():
    r = compute_statuses("Active", "Open", None, None, date(2026, 11, 1), TODAY)
    assert (r.program_status, r.application_status) == ("Expired", "Closed")


def test_no_dates_no_change():
    assert compute_statuses("Verification Pending", "Unknown", None, None, None, TODAY).changed_fields == {}


def test_degree_match_alone_is_not_eligible():
    """With no other checkable criteria, a degree-level match must not be reported as 'Eligible'."""
    r = evaluate(["masters", "phd"], {}, {"desired_degree": "phd", "field_of_study": "Zoology"})
    assert r.overall == "Potentially Eligible"
    assert _results(r)["Full eligibility criteria"] == "manual"


def test_placeholder_criterion_not_added_when_real_rules_exist():
    r = evaluate(["masters"], {"min_cgpa": 3.0}, {"desired_degree": "masters", "cgpa": 3.5})
    assert "Full eligibility criteria" not in _results(r)
    assert r.overall == "Eligible"
