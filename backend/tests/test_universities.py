"""Universities module: search, cards, merit calculator, grounded Q&A, API and seed-data integrity.

The real university dataset is seeded once into an in-memory SQLite database for this module.
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.data.universities_seed import ADMISSION_YEAR, DATASET_VERIFIED_ON, UNIVERSITIES_DATA
from app.db.database import get_db
from app.main import app
from app.models.program import Program
from app.models.university import University
from app.services.universities import seed as seed_module
from app.services.universities.cards import NOT_VERIFIED, build_card
from app.services.universities.merit import calculate_merit
from app.services.universities.search import matches_search_query

NUST = "National University of Sciences and Technology (NUST)"


@pytest.fixture(scope="module")
def seeded():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(seed_module, "engine", engine)
        mp.setattr(seed_module, "SessionLocal", Session)
        seed_module.seed_universities()
        yield Session, mp
    engine.dispose()


@pytest.fixture()
def db(seeded):
    session = seeded[0]()
    yield session
    session.rollback()
    session.close()


@pytest.fixture()
def api(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def _uni(db, name=NUST) -> University:
    return db.scalar(select(University).where(University.name == name))


# ----------------------------------------------------------------- seed data integrity
def test_seed_loads_every_university_with_programmes(db):
    unis = db.scalars(select(University)).all()
    assert len(unis) == len(UNIVERSITIES_DATA)
    assert all(u.programs for u in unis), "every university gets at least one department/programme"


def test_seed_stamps_dataset_constants(db):
    programs = db.scalars(select(Program)).all()
    assert {p.effective_year for p in programs} == {ADMISSION_YEAR}
    assert {p.last_verified for p in programs} == {DATASET_VERIFIED_ON}


def test_seed_never_invents_a_deadline(seeded, db):
    """A university with no deadline on record gets the 'check the portal' text, not a made-up date."""
    db.add(University(name="Test University Without Deadline", sector="public", province="Punjab",
                      city="Lahore", hec_recognition_status="Recognized"))
    db.commit()
    seed_module.seed_departments_and_programs()
    db.expire_all()
    uni = _uni(db, "Test University Without Deadline")
    assert uni.programs
    assert {p.admission_deadline for p in uni.programs} == {seed_module.DEADLINE_UNKNOWN}
    db.delete(uni)
    db.commit()


def test_seed_is_idempotent(db):
    before = (db.query(University).count(), db.query(Program).count())
    seed_module.seed_universities()
    db.expire_all()
    assert (db.query(University).count(), db.query(Program).count()) == before


# ----------------------------------------------------------------- search
@pytest.mark.parametrize("query", ["nust", "NUST", "national university of sciences", "islamabad nust"])
def test_search_finds_nust_by_acronym_name_and_tokens(db, query):
    assert matches_search_query(_uni(db), query)


@pytest.mark.parametrize("query", ["xyz123", "karachi"])
def test_search_rejects_unrelated_queries(db, query):
    assert not matches_search_query(_uni(db), query)


def test_search_matches_programme_names(db):
    uni = _uni(db)
    programme_word = uni.programs[0].name.split()[-1]
    assert matches_search_query(uni, programme_word)


# ----------------------------------------------------------------- cards
def test_card_without_verification_date_is_not_given_a_fake_one():
    uni = University(id=1, name="Unverified U", sector="public", province="Sindh", city="Karachi",
                     hec_recognition_status="Recognized", hec_last_verified=None)
    uni.programs, uni.accreditations, uni.admission_policies = [], [], []
    assert build_card(uni).last_verified_display == NOT_VERIFIED


def test_card_for_unrecognised_university_blocks_admissions():
    uni = University(id=2, name="Fake U", sector="private", province="Punjab", city="Lahore",
                     hec_recognition_status="Not Recognized", hec_last_verified=date(2026, 1, 1))
    uni.programs, uni.accreditations, uni.admission_policies = [], [], []
    card = build_card(uni)
    assert card.admission_policy_status == "Admissions Prohibited"
    assert card.admission_closing_date == "Admissions Banned"
    assert card.program_accreditation_status == "Not Accredited"
    assert card.last_verified_display == "01 January 2026"


# ----------------------------------------------------------------- merit calculator
def test_merit_uses_programme_formula_and_clamps_scores():
    program = Program(id=1, name="BS CS", source_url="https://example.edu.pk", merit_formula={"components": [
        {"key": "matric", "label": "Matric", "weight": 0.1},
        {"key": "test", "label": "Test", "weight": 0.9},
    ]})
    res = calculate_merit(program, {"matric": 150, "test": 50})  # 150 is clamped to 100
    assert res.calculated_merit == pytest.approx(0.1 * 100 + 0.9 * 50)
    assert [c["weight_percent"] for c in res.formula_used] == ["10%", "90%"]


def test_merit_falls_back_to_default_formula():
    res = calculate_merit(Program(id=1, name="BS", source_url="https://x.edu.pk", merit_formula=None),
                          {"matric": 80, "intermediate": 80, "entry_test": 80})
    assert res.calculated_merit == pytest.approx(80)
    assert [c["key"] for c in res.formula_used] == ["matric", "intermediate", "entry_test"]


def test_seeded_formulas_have_weights_summing_to_one(db):
    for p in db.scalars(select(Program)).all():
        comps = (p.merit_formula or {}).get("components") or []
        if comps:
            assert sum(c["weight"] for c in comps) == pytest.approx(1.0, abs=0.011), p.name


# ----------------------------------------------------------------- API
def test_list_and_search_endpoints(api, db):
    all_cards = api.get("/api/universities").json()
    assert len(all_cards) == db.query(University).count()
    assert [c["name"] for c in api.get("/api/universities?search=nust").json()] == [NUST]
    assert api.get("/api/universities?search=xyz123").json() == []


def test_status_filter_returns_only_matching_universities(api):
    cards = api.get("/api/universities?status=not%20recognized").json()
    assert cards and all("not" in c["hec_recognition_status"].lower() or "fake" in c["hec_recognition_status"].lower()
                         or "illegal" in c["hec_recognition_status"].lower() for c in cards)


def test_detail_groups_programmes_by_department(api, db):
    uni = _uni(db)
    detail = api.get(f"/api/universities/{uni.id}").json()
    assert sum(d["programs_count"] for d in detail["departments"]) == len(uni.programs)
    assert api.get("/api/universities/999999").status_code == 404


def test_programme_search_ignores_stop_words(api, db):
    uni = _uni(db)
    results = api.get(f"/api/universities/{uni.id}/programs?search=computer%20department").json()
    assert results and all("computer" in (p["name"] + p["department"]).lower() for p in results)


def test_calculate_merit_endpoint(api, db):
    uni = _uni(db)
    program = uni.programs[0]
    ok = api.post(f"/api/universities/{uni.id}/calculate-merit",
                  json={"program_id": program.id, "scores": {"matric": 90, "intermediate": 85, "entry_test": 70}})
    assert ok.status_code == 200 and 0 <= ok.json()["calculated_merit"] <= 100
    missing = api.post(f"/api/universities/{uni.id}/calculate-merit", json={"program_id": 999999, "scores": {}})
    assert missing.status_code == 404


def test_ask_ai_answers_from_verified_data_and_cites_sources(api, db):
    uni = _uni(db)
    hec = api.post(f"/api/universities/{uni.id}/ask-ai", json={"question": "Is it HEC recognized?"}).json()
    assert hec["verified_data_used"] is True and hec["citations"]
    assert uni.hec_recognition_status in hec["answer"]


def test_ask_ai_admits_when_it_cannot_answer(api, db):
    uni = _uni(db)
    res = api.post(f"/api/universities/{uni.id}/ask-ai", json={"question": "tell me about sports"}).json()
    assert res["verified_data_used"] is False
    assert "could not verify" in res["answer"]


def test_ask_ai_checks_percentage_against_admission_policy(api, db):
    uni = next(u for u in db.scalars(select(University)).all() if u.admission_policies)
    minimum = float(uni.admission_policies[0].min_intermediate_pct)
    above = api.post(f"/api/universities/{uni.id}/ask-ai", json={"question": f"can I apply with {minimum + 5}%?"}).json()
    below = api.post(f"/api/universities/{uni.id}/ask-ai", json={"question": f"can I apply with {minimum - 5}%?"}).json()
    assert "you meet the minimum" in above["answer"]
    assert "below the minimum" in below["answer"]
