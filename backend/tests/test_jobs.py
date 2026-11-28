"""Government jobs module: eligibility rules, list/filter API, and TLS verification of the scrapers."""

import pathlib
import ssl
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.tls import INTERMEDIATES, ssl_context
from app.db.database import Base, get_db
from app.main import app
from app.models.government_job import GovernmentJob, JobSyncLog
from app.schemas.government_job import EligibilityCheckRequest
from app.services.jobs.eligibility import evaluate_job_eligibility
from app.services.jobs.scrapers.base import compute_job_status, official_portal_client


def make_job(**kw) -> GovernmentJob:
    defaults = dict(id=1, title="Lecturer Computer Science", organization="Punjab Higher Education Department",
                    province="Punjab", category="Education", qualification="MS/MPhil Computer Science",
                    official_source="PPSC", official_source_code="PPSC", source_website="https://www.ppsc.gop.pk",
                    official_application_url="https://www.ppsc.gop.pk/apply", status="Active")
    return GovernmentJob(**{**defaults, **kw})


def check(job, **profile):
    return evaluate_job_eligibility(job, EligibilityCheckRequest(job_id=job.id, **profile))


def results(r):
    return {c.criterion: c.is_eligible for c in r.criteria_checks}


# ----------------------------------------------------------------- eligibility rules
@pytest.mark.parametrize("age,expected", [(20, False), (21, True), (35, True), (36, False)])
def test_age_limits_are_inclusive(age, expected):
    r = check(make_job(age_min=21, age_max=35), age=age, province="Punjab")
    assert results(r)["Age Limit"] is expected


def test_gender_restricted_post():
    job = make_job(gender="Female")
    assert results(check(job, gender="Male"))["Gender Eligibility"] is False
    assert results(check(job, gender="Female"))["Gender Eligibility"] is True


def test_provincial_domicile_required():
    job = make_job(province="Sindh")
    assert check(job, province="Punjab").overall_status == "May Not Meet Requirements"
    assert results(check(job, province="Sindh"))["Domicile Requirement"] is True


def test_all_pakistan_post_is_open_to_every_province():
    r = check(make_job(province="All Pakistan"), province="Balochistan")
    assert results(r)["Domicile Requirement"] is True


def test_empty_profile_is_not_reported_as_likely_eligible():
    """Regression: unanswered criteria used to count as passes, so an empty profile was 'Likely Eligible'."""
    r = check(make_job(age_min=21, age_max=35, gender="Female"))
    assert r.overall_status == "Information Needed"


def test_complete_matching_profile_is_likely_eligible():
    r = check(make_job(age_min=21, age_max=35, gender="Female"), age=28, gender="Female", province="Punjab",
              qualification="MS", degree_major="Computer Science")
    assert r.overall_status == "Likely Eligible"
    # Qualification always needs manual confirmation and never decides the outcome.
    assert results(r)["Academic Qualification"] is None


def test_any_failed_criterion_wins_over_unknowns():
    r = check(make_job(age_min=21, age_max=35, province="Sindh"), age=50)
    assert r.overall_status == "May Not Meet Requirements"


@pytest.mark.parametrize("deadline,expected", [
    (date.today() - timedelta(days=1), "Expired"),
    (date.today() + timedelta(days=60), "Active"),
])
def test_job_status_follows_deadline(deadline, expected):
    assert compute_job_status(deadline, "Active") == expected


# ----------------------------------------------------------------- API
@pytest.fixture()
def jobs_api():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine, tables=[GovernmentJob.__table__, JobSyncLog.__table__])
    db = sessionmaker(bind=engine)()
    future = date.today() + timedelta(days=30)
    db.add_all([
        make_job(id=1, application_deadline=future, pay_scale="BPS-17"),
        make_job(id=2, title="Assistant Director", organization="FPSC", province="All Pakistan",
                 category="Administration", official_source="FPSC", official_source_code="FPSC",
                 source_website="https://www.fpsc.gov.pk", official_application_url="https://www.fpsc.gov.pk/apply",
                 application_deadline=future, pay_scale="BPS-17"),
        make_job(id=3, title="Old Post", province="Sindh", status="Expired",
                 application_deadline=date.today() - timedelta(days=10)),
    ])
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
    db.close()


def test_list_hides_expired_jobs_by_default(jobs_api):
    assert {j["id"] for j in jobs_api.get("/api/jobs").json()["items"]} == {1, 2}
    assert {j["id"] for j in jobs_api.get("/api/jobs?show_expired=true").json()["items"]} == {1, 2, 3}


def test_province_filter_includes_all_pakistan_posts(jobs_api):
    assert {j["id"] for j in jobs_api.get("/api/jobs?province=Punjab").json()["items"]} == {1, 2}


def test_keyword_source_and_pagination(jobs_api):
    assert [j["id"] for j in jobs_api.get("/api/jobs?keyword=director").json()["items"]] == [2]
    assert [j["id"] for j in jobs_api.get("/api/jobs?source=FPSC").json()["items"]] == [2]
    page = jobs_api.get("/api/jobs?page=2&page_size=1").json()
    assert page["total"] == 2 and page["total_pages"] == 2 and len(page["items"]) == 1


def test_filters_count_active_jobs_only(jobs_api):
    f = jobs_api.get("/api/jobs/filters").json()
    assert f["total_active_jobs"] == 2
    assert {p["value"]: p["count"] for p in f["provinces"]}["Sindh"] == 0


def test_detail_and_eligibility_404(jobs_api):
    assert jobs_api.get("/api/jobs/1").json()["title"] == "Lecturer Computer Science"
    assert jobs_api.get("/api/jobs/999").status_code == 404
    assert jobs_api.post("/api/jobs/check-eligibility", json={"job_id": 999}).status_code == 404


# ----------------------------------------------------------------- TLS
SCRAPERS_DIR = pathlib.Path(__file__).resolve().parents[1] / "app"


def test_no_outbound_fetcher_disables_certificate_verification():
    offenders = [str(p) for p in SCRAPERS_DIR.rglob("*.py") if "verify=False" in p.read_text(encoding="utf8")]
    assert offenders == []


def test_ssl_context_verifies_and_includes_bundled_intermediates():
    ctx = ssl_context()
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
    pem = INTERMEDIATES.read_text(encoding="utf8")
    assert pem.count("BEGIN CERTIFICATE") >= 3 and "PRIVATE KEY" not in pem


def test_portal_client_uses_verifying_context():
    client = official_portal_client(timeout=5)
    try:
        assert client._transport._pool._ssl_context is ssl_context()
    finally:
        import asyncio
        asyncio.run(client.aclose())
