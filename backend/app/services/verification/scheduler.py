"""Scheduled refresh of official pages and their embeddings."""

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.db.database import SessionLocal
from app.services.verification.knowledge import embed_pending, refresh_official_pages

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _refresh() -> None:
    db = SessionLocal()
    try:
        pages = refresh_official_pages(db)
        embedded = embed_pending(db)
        logger.info("Verification knowledge refresh: %s pages, %s embeddings", pages, embedded)
    except Exception:
        logger.exception("Verification knowledge refresh failed")
    finally:
        db.close()


def start_verification_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.enable_verification_scheduler:
        logger.info("Verification scheduler is disabled.")
        return
    if _scheduler is not None and _scheduler.running:
        return
    interval = max(6, settings.verification_update_interval_hours)
    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _refresh,
        "interval",
        hours=interval,
        id="verification-knowledge",
        replace_existing=True,
        max_instances=1,
        next_run_time=datetime.now(timezone.utc) + timedelta(seconds=90),
    )
    _scheduler.start()
    logger.info("Verification scheduler started. Interval: %sh", interval)


def stop_verification_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Verification scheduler stopped.")
    _scheduler = None
