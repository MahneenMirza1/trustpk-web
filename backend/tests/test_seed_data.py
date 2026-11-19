from app.data.pk_locations import REGIONS, get_locations
from app.data.schemes_seed import SCHEMES
from app.schemas.government_scheme import CATEGORIES
from app.services.schemes.eligibility import RULE_KEYS
from app.services.schemes.url_validation import classify_url


def test_slugs_and_names_unique():
    assert len({s["slug"] for s in SCHEMES}) == len(SCHEMES)
    assert len({s["name"].lower() for s in SCHEMES}) == len(SCHEMES)


def test_every_record_uses_official_links_and_valid_enums():
    for s in SCHEMES:
        assert classify_url(s["official_url"])[0], s["slug"]
        if s.get("apply_url"):
            assert classify_url(s["apply_url"])[0], s["slug"]
        assert s["region"] in REGIONS and s["category"] in CATEGORIES, s["slug"]
        assert set((s.get("eligibility_rules") or {}).keys()) <= RULE_KEYS, s["slug"]


def test_unverified_records_carry_no_unverified_facts():
    for s in SCHEMES:
        if not s["verified"]:
            assert s["program_status"] == "Verification Pending"
            assert not s["benefits"] and not s["eligibility_rules"], s["slug"]
        assert s["verification_notes"], s["slug"]


def test_seed_has_no_invented_dates():
    for s in SCHEMES:
        assert not any(s.get(k) for k in ("opening_date", "closing_date", "expiry_date")), s["slug"]


def test_scheme_districts_exist_in_location_data():
    locations = get_locations()
    for s in SCHEMES:
        for d in s.get("districts") or []:
            assert d in locations[s["region"]], f"{s['slug']}: {d}"
