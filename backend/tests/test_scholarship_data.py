"""Seed integrity, link validation and collector parsers."""

from datetime import date

import pytest

from app.data.scholarships_seed import SCHOLARSHIPS
from app.models.scholarship import DEGREE_LEVELS, FUNDING_TYPES
from app.services.scholarships.collector import extract_dates, find_duplicate, parse_erasmus_catalogue, parse_hec_listing
from app.services.scholarships.eligibility import RULE_KEYS
from app.services.scholarships.links import classify_link


def test_seed_slugs_unique_and_links_official():
    assert len({s["slug"] for s in SCHOLARSHIPS}) == len(SCHOLARSHIPS)
    for s in SCHOLARSHIPS:
        for key in ("official_url", "apply_url", "source_url"):
            if s.get(key):
                assert classify_link(s[key])[0], f"{s['slug']} {key} {s[key]}"


def test_seed_enums_and_rule_keys():
    for s in SCHOLARSHIPS:
        assert set(s["degree_levels"]) <= set(DEGREE_LEVELS), s["slug"]
        assert s["funding_type"] in FUNDING_TYPES, s["slug"]
        assert set((s["eligibility_rules"] or {}).keys()) <= RULE_KEYS, s["slug"]


def test_unverified_records_have_no_facts():
    for s in SCHOLARSHIPS:
        if not s["verified"]:
            assert s["program_status"] == "Verification Pending"
            assert not s["benefits"] and not s["eligibility_rules"] and not s["deadline"], s["slug"]


def test_deadlines_only_where_published():
    with_dates = {s["slug"] for s in SCHOLARSHIPS if s["deadline"] or s["opening_date"]}
    assert with_dates == {"fulbright-pakistan-degree", "rhodes-pakistan", "humboldt-research-fellowship",
                          "eiffel-excellence", "hec-overseas-ms-phd-phase-3", "lums-nop"}


@pytest.mark.parametrize("url,vouched,ok", [
    ("https://www.hec.gov.pk/x", None, True),
    ("https://www.chevening.org/apply/", None, True),
    ("https://knight-hennessy.stanford.edu/admission", None, True),
    ("https://www.quanteem.eu/", None, False),
    ("https://www.quanteem.eu/", "https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en", True),
    ("https://www.quanteem.eu/", "https://some-blog.com/list", False),
    ("http://www.hec.gov.pk/x", None, False),
    ("https://pkportals.pk/scholarships", None, False),
])
def test_link_classification(url, vouched, ok):
    assert classify_link(url, vouched)[0] is ok


ERASMUS_HTML = """
<article class="ecl-card"><div class="ecl-content-block__title"><a href="https://www.quanteem.eu/">
<span class="ecl-link__label">Quantum Technologies and Engineering Erasmus Mundus Master Plus</span></a></div>
<div class="ecl-content-block__description"><p>QuanTEEM plus - Project overview<br/>
<a href="https://erasmus-plus.ec.europa.eu/projects/search/details/101325739">link</a></p></div></article>
<article class="ecl-card"><div class="ecl-content-block__title"><a href="https://microscom.eu/">
<span>Erasmus Mundus Joint Master Degree in Advanced Microscopy with Artificial Intelligence</span></a></div></article>
"""


def test_parse_erasmus_catalogue():
    items = parse_erasmus_catalogue(ERASMUS_HTML, "https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en")
    assert [i["url"] for i in items] == ["https://www.quanteem.eu/", "https://microscom.eu/"]
    assert items[0]["suggested"]["degree_levels"] == ["masters"]
    assert items[0]["suggested"]["project_page"].endswith("101325739")


def test_parse_hec_listing_skips_non_scholarships():
    html = """<a href="/english/scholarshipsgrants/USP-GB/Pages/default.aspx">Undergraduate Scholarship Program for GB</a>
              <a href="/english/scholarshipsgrants/HAG/Pages/default.aspx">Alumni Gateway</a>
              <a href="/english/scholarshipsgrants/ARL-FS/SHN/Pages/default.aspx">Scholarship for Hungarian Nationals</a>"""
    items = parse_hec_listing(html, "https://www.hec.gov.pk/english/scholarshipsgrants/Pages/default.aspx")
    assert [i["name"] for i in items] == ["Undergraduate Scholarship Program for GB"]


def test_extract_dates_ignores_yearless_dates():
    text = "Deadline: January 6, 2027. Opens 15 March 2027. Closing date 20 October."
    assert extract_dates(text) == [date(2027, 1, 6), date(2027, 3, 15)]


def test_duplicate_detection():
    existing = [(1, "Fulbright Degree Program (Master's & PhD)", "https://www.usefp.org/scholarships/fulbright-degree.cfm", None)]
    assert find_duplicate("Fulbright Degree Program (Masters & PhD)", "https://x.edu/", existing) == 1
    assert find_duplicate("Something else", "https://www.usefp.org/scholarships/fulbright-degree.cfm/", existing) == 1
    assert find_duplicate("Chevening Scholarships", "https://www.chevening.org/", existing) is None
