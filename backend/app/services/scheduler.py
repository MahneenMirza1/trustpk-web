"""Background loops: jobs sync (every few hours), weekly scheme verification and weekly scholarship collection."""

import asyncio
from datetime import datetime, timezone
import logging
from app.core.config import get_settings
from app.db.database import SessionLocal
from app.services.jobs.sync_service import JobSyncService

logger = logging.getLogger(__name__)

_scheduler_task: asyncio.Task | None = None
_is_running = False

# Sync-log statuses that mean a weekly run actually finished. "failed" (including runs interrupted
# by a restart) and "running" do not count towards the weekly schedule.
COMPLETED_RUN_STATUSES = ("success", "partial")


async def _run_periodic_sync():
    """Background loop that periodically refreshes government jobs from official sources."""
    settings = get_settings()
    interval_seconds = max(1800, settings.job_update_interval_hours * 3600)  # at least 30 mins

    logger.info(f"Government Jobs scheduler started. Interval: {settings.job_update_interval_hours}h ({interval_seconds}s)")

    # Run initial sync after a short delay on startup
    await asyncio.sleep(5)
    try:
        db = SessionLocal()
        try:
            service = JobSyncService(db)
            logger.info("Executing initial startup sync for government jobs...")
            await service.sync_all_sources()
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error during startup job sync: {e}", exc_info=True)

    while _is_running:
        try:
            await asyncio.sleep(interval_seconds)
            if not _is_running:
                break

            logger.info(f"Executing scheduled government jobs refresh at {datetime.now(timezone.utc)}")
            db = SessionLocal()
            try:
                service = JobSyncService(db)
                await service.sync_all_sources()
            finally:
                db.close()
        except asyncio.CancelledError:
            logger.info("Government Jobs scheduler task was cancelled.")
            break
        except Exception as e:
            logger.error(f"Error in periodic jobs sync: {e}", exc_info=True)


def start_scheduler():
    """Start the background sync scheduler if enabled in settings."""
    global _scheduler_task, _is_running
    settings = get_settings()
    if not settings.enable_job_scheduler:
        logger.info("Government Jobs scheduler is disabled in settings.")
        return

    if _scheduler_task is None or _scheduler_task.done():
        _is_running = True
        _scheduler_task = asyncio.create_task(_run_periodic_sync())
        logger.info("Background jobs sync task created.")


def stop_scheduler():
    """Stop the background sync scheduler gracefully."""
    global _is_running
    _is_running = False
    if _scheduler_task and not _scheduler_task.done():
        _scheduler_task.cancel()
        logger.info("Background jobs sync task cancelled.")


# ---------------------------------------------------------------------------
# Government Schemes weekly verification agent
# ---------------------------------------------------------------------------
_scheme_task: asyncio.Task | None = None


async def _run_weekly_scheme_checks():
    """Seed verified schemes, then run the verification agent on a weekly cadence.

    The last run time is read from scheme_sync_logs so restarts do not trigger extra crawls.
    """
    from sqlalchemy import select

    from app.models.government_scheme import SchemeSyncLog
    from app.services.schemes.monitor import SchemeMonitor

    settings = get_settings()
    interval = max(1, settings.scheme_update_interval_days) * 86400
    await asyncio.sleep(30)  # let the API start serving first

    while _is_scheme_running:
        try:
            db = SessionLocal()
            try:
                # Only finished runs count: an interrupted/failed run is retried (at most every 6h)
                # instead of pushing the next attempt a full interval away.
                last = db.scalar(select(SchemeSyncLog).where(SchemeSyncLog.trigger == "scheduled",
                                                             SchemeSyncLog.status.in_(COMPLETED_RUN_STATUSES))
                                 .order_by(SchemeSyncLog.id.desc()).limit(1))
                now = datetime.now(timezone.utc)
                due_in = 0.0
                if last and last.started_at:
                    due_in = interval - (now - last.started_at).total_seconds()
                if due_in <= 0:
                    logger.info("Running weekly government schemes verification.")
                    await SchemeMonitor(db).run(trigger="scheduled")
                    due_in = interval
            finally:
                db.close()
            await asyncio.sleep(min(max(due_in, 60), 6 * 3600))  # re-evaluate at least every 6h
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in weekly scheme verification: {e}", exc_info=True)
            await asyncio.sleep(3600)


_is_scheme_running = False


def start_scheme_scheduler():
    global _scheme_task, _is_scheme_running
    if not get_settings().enable_scheme_scheduler:
        logger.info("Government Schemes scheduler is disabled in settings.")
        return
    if _scheme_task is None or _scheme_task.done():
        _is_scheme_running = True
        _scheme_task = asyncio.create_task(_run_weekly_scheme_checks())


def stop_scheme_scheduler():
    global _is_scheme_running
    _is_scheme_running = False
    if _scheme_task and not _scheme_task.done():
        _scheme_task.cancel()


# ---------------------------------------------------------------------------
# Scholarships weekly data collector
# ---------------------------------------------------------------------------
_scholarship_task: asyncio.Task | None = None
_is_scholarship_running = False


async def _run_weekly_scholarship_collection():
    from sqlalchemy import select

    from app.models.scholarship import ScholarshipSyncLog
    from app.services.scholarships.collector import ScholarshipCollector
    from app.services.scholarships.matching import refresh_embeddings

    interval = max(1, get_settings().scholarship_update_interval_days) * 86400
    await asyncio.sleep(90)  # after startup embedding + scheme checks

    while _is_scholarship_running:
        try:
            db = SessionLocal()
            try:
                last = db.scalar(select(ScholarshipSyncLog).where(ScholarshipSyncLog.trigger == "scheduled",
                                                                  ScholarshipSyncLog.status.in_(COMPLETED_RUN_STATUSES))
                                 .order_by(ScholarshipSyncLog.id.desc()).limit(1))
                due_in = 0.0
                if last and last.started_at:
                    due_in = interval - (datetime.now(timezone.utc) - last.started_at).total_seconds()
                if due_in <= 0:
                    logger.info("Running weekly scholarship data collection.")
                    await ScholarshipCollector(db).run(trigger="scheduled")
                    await asyncio.to_thread(refresh_embeddings, db)
                    due_in = interval
            finally:
                db.close()
            await asyncio.sleep(min(max(due_in, 60), 6 * 3600))
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in weekly scholarship collection: {e}", exc_info=True)
            await asyncio.sleep(3600)


def start_scholarship_scheduler():
    global _scholarship_task, _is_scholarship_running
    if not get_settings().enable_scholarship_scheduler:
        logger.info("Scholarship scheduler is disabled in settings.")
        return
    if _scholarship_task is None or _scholarship_task.done():
        _is_scholarship_running = True
        _scholarship_task = asyncio.create_task(_run_weekly_scholarship_collection())


def stop_scholarship_scheduler():
    global _is_scholarship_running
    _is_scholarship_running = False
    if _scholarship_task and not _scholarship_task.done():
        _scholarship_task.cancel()
