"""Public on-demand jobs sync is throttled; scrapers are stubbed so no network is used."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.jobs import catalog as jobs_catalog
from app.db.database import Base, get_db
from app.main import app
from app.models.government_job import GovernmentJob, JobSyncLog
from app.services.jobs.sync_service import JobSyncService
from tests.conftest import ADMIN_HEADERS


@pytest.fixture()
def jobs_client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine, tables=[GovernmentJob.__table__, JobSyncLog.__table__])
    session = sessionmaker(bind=engine)()
    calls: list[str] = []

    async def fake_sync(self, code):
        calls.append(code)
        now = datetime.now(timezone.utc)
        self.db.add(JobSyncLog(source_code=code, source_name=code, status="success", started_at=now, completed_at=now))
        self.db.commit()
        return {"source_code": code, "status": "success"}

    monkeypatch.setattr(JobSyncService, "sync_source", fake_sync)
    app.dependency_overrides[get_db] = lambda: session
    yield TestClient(app), session, calls
    app.dependency_overrides.clear()
    session.close()


def test_second_public_sync_within_cooldown_is_skipped(jobs_client):
    client, _, calls = jobs_client
    first = client.post("/api/jobs/sync?source=PPSC").json()
    assert first["result"]["status"] == "success" and calls == ["PPSC"]

    second = client.post("/api/jobs/sync?source=ppsc").json()
    assert second["result"] is None and second["skipped"] == ["PPSC"]
    assert calls == ["PPSC"]  # portal not scraped again


def test_admin_token_bypasses_cooldown(jobs_client):
    client, _, calls = jobs_client
    client.post("/api/jobs/sync?source=PPSC")
    client.post("/api/jobs/sync?source=PPSC", headers=ADMIN_HEADERS)
    assert calls == ["PPSC", "PPSC"]


def test_sync_allowed_again_after_cooldown(jobs_client):
    client, session, calls = jobs_client
    old = datetime.now(timezone.utc) - jobs_catalog.SYNC_COOLDOWN - timedelta(minutes=1)
    session.add(JobSyncLog(source_code="FPSC", source_name="FPSC", status="success", started_at=old, completed_at=old))
    session.commit()
    client.post("/api/jobs/sync?source=FPSC")
    assert calls == ["FPSC"]


def test_unknown_source_is_404(jobs_client):
    client, _, calls = jobs_client
    assert client.post("/api/jobs/sync?source=NOPE").status_code == 404
    assert calls == []
