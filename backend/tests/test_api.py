from tests.conftest import ADMIN_HEADERS


def _slugs(response):
    return {i["slug"] for i in response.json()["items"]}


def test_region_filter_includes_federal_schemes(client):
    data = client.get("/api/schemes", params={"region": "Sindh", "page_size": 100}).json()
    assert {i["region"] for i in data["items"]} == {"Sindh", "Federal"}
    only = client.get("/api/schemes", params={"region": "Sindh", "include_federal": False, "page_size": 100}).json()
    assert {i["region"] for i in only["items"]} == {"Sindh"}


def test_district_filter_excludes_district_limited_schemes(client):
    lahore = client.get("/api/schemes", params={"region": "Punjab", "district": "Lahore", "page_size": 100})
    layyah = client.get("/api/schemes", params={"region": "Punjab", "district": "Layyah", "page_size": 100})
    assert "pspa-zewar-e-taleem" not in _slugs(lahore)
    assert "pspa-zewar-e-taleem" in _slugs(layyah)


def test_city_maps_to_district(client):
    res = client.get("/api/schemes", params={"region": "Punjab", "city": "Layyah", "page_size": 100})
    assert "pspa-zewar-e-taleem" in _slugs(res)


def test_search_detail_and_filters(client):
    assert client.get("/api/schemes", params={"q": "Kafaalat"}).json()["total"] >= 1
    detail = client.get("/api/schemes/benazir-kafaalat").json()
    assert detail["official_link_valid"] and detail["benefits"]
    filters = client.get("/api/schemes/filters").json()
    assert {r["value"] for r in filters["regions"]} >= {"Federal", "Gilgit-Baltistan"}
    assert client.get("/api/schemes/does-not-exist").status_code == 404


def test_bookmark_ids_lookup(client):
    ids = [client.get(f"/api/schemes/{slug}").json()["id"] for slug in ("benazir-kafaalat", "pspa-humqadam")]
    res = client.get("/api/schemes", params={"ids": ",".join(map(str, ids))})
    assert _slugs(res) == {"benazir-kafaalat", "pspa-humqadam"}


def test_eligibility_and_recommendations(client):
    profile = {"region": "Punjab", "district": "Lahore", "has_disability": True, "pmt_score": 20, "age": 30}
    assert client.post("/api/schemes/pspa-humqadam/eligibility", json=profile).json()["overall"] == "Eligible"
    rec = client.post("/api/schemes/recommendations", json={"profile": profile, "limit": 5}).json()
    assert rec["items"][0]["eligibility"]["overall"] == "Eligible"
    assert all(i["eligibility"]["overall"] != "Not Eligible" for i in rec["items"])


def test_invalid_profile_rejected(client):
    assert client.post("/api/schemes/recommendations", json={"profile": {"region": "Mars"}}).status_code == 422


def test_admin_requires_token(client):
    assert client.get("/api/admin/schemes").status_code == 401
    assert client.get("/api/admin/schemes/1", headers={"X-Admin-Token": "wrong"}).status_code == 401
    assert client.get("/api/admin/schemes", headers=ADMIN_HEADERS).status_code == 200


def test_admin_update_rejects_unofficial_url_and_logs_changes(client):
    sid = client.get("/api/schemes/benazir-kafaalat").json()["id"]
    bad = client.put(f"/api/admin/schemes/{sid}", json={"official_url": "https://bisp8171.com/"}, headers=ADMIN_HEADERS)
    assert bad.status_code == 422
    ok = client.put(f"/api/admin/schemes/{sid}", json={"helpline": "0800-26477 (toll free)"}, headers=ADMIN_HEADERS)
    assert ok.status_code == 200
    assert ok.json()["change_logs"][0]["action"] == "updated"


def test_admin_create_rejects_duplicates(client):
    body = {"name": "Benazir Kafaalat Programme", "region": "Federal", "category": "Social Protection",
            "department": "BISP", "short_description": "Duplicate record test.", "official_url": "https://www.bisp.gov.pk/"}
    assert client.post("/api/admin/schemes", json=body, headers=ADMIN_HEADERS).status_code == 409


def test_admin_verify_and_deactivate(client):
    sid = client.get("/api/schemes/punjab-kissan-card").json()["id"]
    verified = client.post(f"/api/admin/schemes/{sid}/verify", json={"note": "Checked portal"}, headers=ADMIN_HEADERS).json()
    assert verified["program_status"] == "Active" and verified["last_verified_at"]
    client.post(f"/api/admin/schemes/{sid}/deactivate", headers=ADMIN_HEADERS)
    assert client.get(f"/api/schemes/{sid}").status_code == 404


def test_review_queue_and_seed_idempotency(client, db_session):
    from app.services.schemes.seed import seed_schemes

    items = client.get("/api/admin/schemes/review-items", headers=ADMIN_HEADERS).json()
    assert items[0]["severity"] == "high"  # the compromised BEEF page sorts first
    assert seed_schemes(db_session)["added"] == 0
