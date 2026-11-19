"""Scholarships API: filters, semantic search/matching, eligibility, alerts data, admin workflow and auth."""

from datetime import date, timedelta

from app.models.scholarship import ScholarshipCandidate
from tests.conftest import ADMIN_HEADERS

BASE = "/api/scholarships"


def _slugs(res):
    return [i["slug"] for i in res.json()["items"]]


def test_list_and_filters(client):
    data = client.get(BASE, params={"page_size": 100}).json()
    assert data["total"] >= 40
    phd = client.get(BASE, params={"degree": "phd", "page_size": 100}).json()["items"]
    assert phd and all("phd" in i["degree_levels"] for i in phd)
    full = client.get(BASE, params={"funding": "fully_funded", "page_size": 100}).json()["items"]
    assert full and all(i["funding_type"] == "fully_funded" for i in full)
    uk = client.get(BASE, params={"country": "United Kingdom", "page_size": 100}).json()["items"]
    assert {i["country"] for i in uk} == {"United Kingdom"}
    gb = _slugs(client.get(BASE, params={"province": "Gilgit-Baltistan", "page_size": 100}))
    assert "hec-usp-gilgit-baltistan" in gb and "hec-gwadar-undergraduate" not in gb
    capped = client.get(BASE, params={"max_min_cgpa": 2.5, "page_size": 100}).json()["items"]
    assert all(i["min_cgpa"] is None or i["min_cgpa"] <= 2.5 for i in capped)
    filters = client.get(f"{BASE}/filters").json()
    assert any(c["value"] == "United Kingdom" for c in filters["countries"])


def test_semantic_search_finds_related_fields(client):
    """A Genetics/Zoology search surfaces the HEC scholarship listing 'Health, Biotechnology & Life Sciences'."""
    for term in ("Genetics", "Zoology", "Molecular Biology"):
        res = client.get(BASE, params={"q": term, "page_size": 10}).json()
        assert "hec-overseas-ms-phd-phase-3" in [i["slug"] for i in res["items"]], term
        assert res["search_method"]


def test_sorting(client):
    by_deadline = client.get(BASE, params={"sort": "deadline", "application_status": "Open"}).json()["items"]
    dated = [i["deadline"] for i in by_deadline if i["deadline"]]
    assert dated == sorted(dated)
    funding = client.get(BASE, params={"sort": "funding", "page_size": 100}).json()["items"]
    assert funding[0]["funding_type"] == "fully_funded"


def test_detail_and_statuses(client):
    fulbright = client.get(f"{BASE}/fulbright-pakistan-degree").json()
    assert fulbright["application_status"] == "Closed" and fulbright["program_status"] == "Active"  # closed ≠ expired
    humboldt = client.get(f"{BASE}/humboldt-research-fellowship").json()
    assert humboldt["application_status"] == "Upcoming"
    lums = client.get(f"{BASE}/lums-nop").json()
    assert lums["official_link_valid"] and lums["deadline"] == "2027-02-23"


def test_eligibility_endpoint_and_disclaimer(client):
    profile = {"desired_degree": "masters", "cgpa": 3.4, "age": 27, "nationality": "Pakistan", "field_of_study": "Zoology"}
    res = client.post(f"{BASE}/hec-overseas-ms-phd-phase-3/eligibility", json=profile).json()
    items = {i["criterion"]: i["result"] for i in res["items"]}
    assert items["Academic grades"] == "met" and items["Age"] == "met" and items["Academic field"] == "met"
    assert res["overall"] == "Potentially Eligible"  # manual items remain (HAT, education years)
    assert "not an official decision" in res["disclaimer"]
    too_old = client.post(f"{BASE}/hec-overseas-ms-phd-phase-3/eligibility", json={**profile, "age": 31}).json()
    assert too_old["overall"] == "Not Eligible"


def test_matches_rank_related_field_and_explain(client):
    profile = {"desired_degree": "phd", "field_of_study": "Molecular Biology", "research_interests": "genetics of crop disease",
               "cgpa": 3.5, "age": 28, "nationality": "Pakistan", "preferred_countries": ["Germany"]}
    res = client.post(f"{BASE}/matches", json={"profile": profile, "limit": 50}).json()
    slugs = [i["scholarship"]["slug"] for i in res["items"]]
    assert "hec-overseas-ms-phd-phase-3" in slugs
    assert all(i["eligibility"]["overall"] != "Not Eligible" for i in res["items"])
    assert all("bachelors" not in i["scholarship"]["degree_levels"] or "phd" in i["scholarship"]["degree_levels"]
               for i in res["items"])
    hec = next(i for i in res["items"] if i["scholarship"]["slug"] == "hec-overseas-ms-phd-phase-3")
    assert any("Molecular Biology" in r for r in hec["reasons"])
    assert "rule-based eligibility" in res["matching_method"]


def test_profile_validation(client):
    assert client.post(f"{BASE}/matches", json={"profile": {"cgpa": 7}}).status_code == 422
    assert client.post(f"{BASE}/matches", json={"profile": {"desired_degree": "diploma"}}).status_code == 422


def test_stats_and_calendar(client):
    stats = client.get(f"{BASE}/stats").json()
    assert stats["total_listed"] >= 40 and stats["open_now"] >= 1 and stats["fully_funded"] >= 5
    today = date.today()
    cal = client.get(f"{BASE}/calendar", params={"start": "2026-01-01", "end": "2027-03-31"}).json()
    assert {"lums-nop", "eiffel-excellence"} <= {i["slug"] for i in cal}
    assert client.get(f"{BASE}/calendar", params={"start": today.isoformat(),
                                                    "end": (today + timedelta(days=900)).isoformat()}).status_code == 422


def test_admin_auth(client):
    assert client.get("/api/admin/scholarships").status_code == 401
    assert client.get("/api/admin/scholarships/1", headers={"X-Admin-Token": "nope"}).status_code == 401
    assert client.get("/api/admin/scholarships/stats", headers=ADMIN_HEADERS).status_code == 200


def test_admin_create_validation_and_duplicates(client):
    body = {"name": "Test University Merit Scholarship", "provider": "Test University", "country": "Pakistan",
            "degree_levels": ["bachelors"], "description": "Merit scholarship for testing.",
            "official_url": "https://pkportals.pk/test"}
    assert client.post("/api/admin/scholarships", json=body, headers=ADMIN_HEADERS).status_code == 422
    body["official_url"] = "https://www.nust.edu.pk/admissions/scholarships/"
    body["eligibility_rules"] = {"min_gpa": 3}
    assert client.post("/api/admin/scholarships", json=body, headers=ADMIN_HEADERS).status_code == 422
    body["eligibility_rules"] = {"min_cgpa": 3.2}
    created = client.post("/api/admin/scholarships", json=body, headers=ADMIN_HEADERS)
    assert created.status_code == 201 and created.json()["min_cgpa"] == 3.2
    dup = {**body, "name": "Test University Merit Scholarships"}
    assert client.post("/api/admin/scholarships", json=dup, headers=ADMIN_HEADERS).status_code == 409


def test_admin_deadline_edit_closes_and_logs(client):
    sid = client.get(f"{BASE}/lums-nop").json()["id"]
    past = (date.today() - timedelta(days=1)).isoformat()
    res = client.put(f"/api/admin/scholarships/{sid}", json={"opening_date": "2026-01-01", "deadline": past},
                     headers=ADMIN_HEADERS).json()
    assert res["application_status"] == "Closed" and res["program_status"] == "Active"
    assert res["change_logs"][0]["action"] == "updated"


def test_candidate_approval_flow(client, db_session):
    catalogue = "https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en"
    fresh = ScholarshipCandidate(source="erasmus_catalogue", name="Erasmus Mundus Master in Marine Biotechnology",
                                 url="https://www.eu-conexus.eu/en/marine-biotechnology/", source_url=catalogue,
                                 suggested={"provider": "Erasmus Mundus consortium (EU-funded)", "country": "Multiple",
                                            "degree_levels": ["masters"], "funding_type": "varies"})
    dup = ScholarshipCandidate(source="hec_listing", name="HEC Need Based Scholarships",
                               url="https://www.hec.gov.pk/english/scholarshipsgrants/NBS2/Pages/default.aspx",
                               source_url="https://www.hec.gov.pk/english/scholarshipsgrants/Pages/default.aspx")
    db_session.add_all([fresh, dup])
    db_session.commit()
    pending = client.get("/api/admin/scholarships/candidates", headers=ADMIN_HEADERS).json()
    assert len(pending) == 2
    assert client.get(BASE, params={"q": "Marine Biotechnology"}).json()["items"] == [] or \
        "erasmus-mundus-master-in-marine-biotechnology" not in _slugs(client.get(BASE, params={"q": "Marine"}))
    out = client.post("/api/admin/scholarships/candidates/approve", json={"ids": [fresh.id, dup.id]},
                      headers=ADMIN_HEADERS).json()
    status = {c["name"]: c["status"] for c in out}
    assert status["Erasmus Mundus Master in Marine Biotechnology"] == "approved"
    assert status["HEC Need Based Scholarships"] == "rejected"  # duplicate
    published = client.get(f"{BASE}/erasmus-mundus-master-in-marine-biotechnology").json()
    assert published["program_status"] == "Verification Pending" and published["official_link_valid"]


def test_duplicates_merge_expire_and_delete(client):
    sid = client.get(f"{BASE}/gates-cambridge").json()["id"]
    expired = client.post(f"/api/admin/scholarships/{sid}/expire", headers=ADMIN_HEADERS).json()
    assert expired["program_status"] == "Expired"
    assert "gates-cambridge" not in _slugs(client.get(BASE, params={"page_size": 100}))
    assert "gates-cambridge" in _slugs(client.get(BASE, params={"page_size": 100, "show_expired": True}))
    assert client.delete(f"/api/admin/scholarships/{sid}", headers=ADMIN_HEADERS).status_code == 200
    assert client.get(f"{BASE}/gates-cambridge").status_code == 404
    assert isinstance(client.get("/api/admin/scholarships/duplicates", headers=ADMIN_HEADERS).json(), list)
