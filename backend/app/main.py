import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text

from app.api.routes import admin_users, auth, health, jobs, scholarships, schemes, universities
from app.core.config import get_settings
from app.db.database import Base, SessionLocal, engine
from app.models.university import University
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
from app.services.universities.seed import seed_universities


settings = get_settings()
logger = logging.getLogger(__name__)


def _embed_scholarships():
    db = SessionLocal()
    try:
        refresh_embeddings(db)
    except Exception as exc:  # never block startup on the embedding model
        logger.error("Scholarship embedding refresh failed: %s", exc, exc_info=True)
    finally:
        db.close()


def _seed_universities_if_empty(db) -> None:
    """Load the university dataset on a brand-new database. Existing data is never touched."""
    if db.scalar(select(func.count()).select_from(University)):
        return
    try:
        logger.info("Universities table is empty; loading the university dataset.")
        seed_universities()  # also seeds departments, programmes, policies and merit history
    except Exception as exc:  # never block startup on optional seed data
        logger.error("University seed failed: %s", exc, exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_auth_settings()  # refuse unsafe production config before serving
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _seed_universities_if_empty(db)
        seed_schemes(db)  # idempotent: only inserts verified seed records that are missing
        close_interrupted_runs(db)
        seed_scholarships(db)  # idempotent
        close_scholarship_runs(db)
    finally:
        db.close()
    embed_task = asyncio.create_task(asyncio.to_thread(_embed_scholarships))  # model load can take seconds
    start_scheduler()
    start_scheme_scheduler()
    start_scholarship_scheduler()
    yield
    embed_task.cancel()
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


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if settings.is_production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(admin_users.router)
app.include_router(universities.router)
app.include_router(jobs.router)
app.include_router(schemes.router)
app.include_router(schemes.admin_router)
app.include_router(scholarships.router)
app.include_router(scholarships.admin_router)


@app.get("/")
def root() -> dict[str, str]:
    """Root endpoint confirming the API is running."""
    return {"message": "TrustPK API is running"}