"""Test fixtures: an in-memory SQLite database wired into the FastAPI app (no lifespan / scheduler)."""

import os

os.environ["DATABASE_URL"] = "sqlite://"  # tests never touch Postgres
os.environ["ADMIN_API_TOKEN"] = "test-admin-token"
os.environ["ENABLE_JOB_SCHEDULER"] = "false"
os.environ["ENABLE_SCHEME_SCHEDULER"] = "false"
os.environ["ENABLE_SCHOLARSHIP_SCHEDULER"] = "false"
os.environ["EMAIL_BACKEND"] = "memory"  # OTP emails are captured, never sent
os.environ["SECRET_KEY"] = "test-secret-key-for-otp-hashing-0123456789"
# Deterministic embedder for tests; the real model is exercised in tests/test_semantic_model.py when available.
os.environ.setdefault("EMBEDDING_BACKEND", "hashing")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import government_scheme, scholarship  # noqa: E402
from app.services.schemes.seed import seed_schemes  # noqa: E402
from app.services.scholarships.matching import refresh_embeddings  # noqa: E402
from app.services.scholarships.seed import seed_scholarships  # noqa: E402

get_settings.cache_clear()

ADMIN_HEADERS = {"X-Admin-Token": "test-admin-token"}

_TABLES = [
    government_scheme.GovernmentScheme.__table__,
    government_scheme.SchemeChangeLog.__table__,
    government_scheme.SchemeReviewItem.__table__,
    government_scheme.SchemeSyncLog.__table__,
    scholarship.Scholarship.__table__,
    scholarship.ScholarshipChangeLog.__table__,
    scholarship.ScholarshipCandidate.__table__,
    scholarship.ScholarshipReviewItem.__table__,
    scholarship.ScholarshipSyncLog.__table__,
]


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine, tables=_TABLES)
    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    seed_schemes(session)
    seed_scholarships(session)
    refresh_embeddings(session)
    yield session
    session.close()


@pytest.fixture()
def client(db_session):
    def _override():
        yield db_session

    app.dependency_overrides[get_db] = _override
    # Not used as a context manager, so the lifespan (Postgres, schedulers) does not run.
    yield TestClient(app)
    app.dependency_overrides.clear()
