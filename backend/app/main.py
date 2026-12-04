import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.routes import auth, health, jobs, scholarships, schemes, universities, verification
from app.core.config import get_settings
from app.db.database import Base, SessionLocal, engine
from app.services.scheduler import (
    start_scheduler,
    start_scheme_scheduler,
    start_scholarship_scheduler,
    stop_scheduler,
    stop_scheme_scheduler,
    stop_scholarship_scheduler,
)
from app.services.scholarships.collector import close_interrupted_runs as close_scholarship_runs
from app.services.scholarships.matching import refresh_embeddings
from app.services.scholarships.seed import seed_scholarships
from app.services.schemes.monitor import close_interrupted_runs
from app.services.schemes.seed import seed_schemes
from app.services.verification.knowledge import embed_pending, sync_knowledge
from app.services.verification.scheduler import start_verification_scheduler, stop_verification_scheduler


settings = get_settings()
logger = logging.getLogger(__name__)


def _prepare_verification():
    db = SessionLocal()
    try:
        sync_knowledge(db)
        embed_pending(db)
    except Exception as exc:  # never block startup on the knowledge base
        logger.error("Verification knowledge setup failed: %s", exc, exc_info=True)
    finally:
        db.close()


def _embed_scholarships():
    db = SessionLocal()
    try:
        refresh_embeddings(db)
    except Exception as exc:  # never block startup on the embedding model
        logger.error("Scholarship embedding refresh failed: %s", exc, exc_info=True)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN NOT NULL DEFAULT FALSE"))
            conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS verification_code_hash VARCHAR(64)"))
            conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS verification_code_expires_at TIMESTAMPTZ"))
            conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS province VARCHAR(80)"))
    db = SessionLocal()
    try:
        seed_schemes(db)  # idempotent: only inserts verified seed records that are missing
        close_interrupted_runs(db)
        seed_scholarships(db)  # idempotent
        close_scholarship_runs(db)
    finally:
        db.close()
    embed_task = asyncio.create_task(asyncio.to_thread(_embed_scholarships))  # model load can take seconds
    verify_task = asyncio.create_task(asyncio.to_thread(_prepare_verification))
    start_scheduler()
    start_scheme_scheduler()
    start_scholarship_scheduler()
    start_verification_scheduler()
    yield
    embed_task.cancel()
    verify_task.cancel()
    stop_verification_scheduler()
    stop_scholarship_scheduler()
    stop_scheme_scheduler()
    stop_scheduler()


app = FastAPI(
    title="TrustPK API",
    description="AI-Powered Citizen Digital Assistant for Government Awareness, Education, and Cybersecurity",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(universities.router)
app.include_router(jobs.router)
app.include_router(schemes.router)
app.include_router(schemes.admin_router)
app.include_router(scholarships.router)
app.include_router(scholarships.admin_router)
app.include_router(verification.router)


@app.get("/")
def root() -> dict[str, str]:
    """Root endpoint confirming the API is running."""
    return {"message": "TrustPK API is running"}