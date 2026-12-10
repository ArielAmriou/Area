"""App scheduler: runs the periodic tasks of the modules inside the API process.

APScheduler is started and stopped by the FastAPI lifespan in app/main.py.
"""

from apscheduler.schedulers.background import BackgroundScheduler

from app.modules.hooks import schedule_due_hooks

TICK_SECONDS = 10
"""Pause between two passes over the hooks table."""


def create_scheduler() -> BackgroundScheduler:
    """Build the scheduler that runs schedule_due_hooks() every TICK_SECONDS.

    BackgroundScheduler runs the job in a thread pool, so the synchronous
    database calls never block the event loop. max_instances=1 and
    coalesce=True: a slow pass is never doubled, and missed passes run once.
    """
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        schedule_due_hooks,
        "interval",
        seconds=TICK_SECONDS,
        id="schedule_due_hooks",
        max_instances=1,
        coalesce=True,
    )
    return scheduler
