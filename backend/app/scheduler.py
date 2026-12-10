"""Hook scheduler: puts every hook that is due in the in-memory hook queue.

APScheduler runs schedule_due_hooks() every TICK_SECONDS inside the API
process (started and stopped by the FastAPI lifespan in app/main.py).
"""

from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import func, select, update

from app.core.database import SessionLocal
from app.hook_queue import HookCheck, hook_queue
from app.models.hook import Hook

TICK_SECONDS = 5
"""Pause between two passes over the hooks table."""

HOOK_INTERVAL = timedelta(minutes=1)
"""Delay between two checks of the same hook (per-hook intervals come later)."""

BATCH_SIZE = 500
"""Most hooks handled in one transaction."""


def schedule_due_hooks() -> int:
    """Queue a check for every due hook and move its next run forward.

    The hooks are locked (FOR UPDATE SKIP LOCKED) and their next_run_at moved
    in one transaction, so two API processes never take the same hook. They
    are queued only after the commit: if the commit fails, nothing is queued.
    Returns the number of checks queued.
    """
    with SessionLocal.begin() as db:
        hooks = db.scalars(
            select(Hook)
            .where(Hook.enable, Hook.next_run_at <= func.now())
            .order_by(Hook.next_run_at)
            .limit(BATCH_SIZE)
            .with_for_update(skip_locked=True)
        ).all()
        if not hooks:
            return 0
        checks = [HookCheck(hook_id=h.id, workflow_id=h.workflow_id) for h in hooks]

        db.execute(
            update(Hook)
            .where(Hook.id.in_([check.hook_id for check in checks]))
            .values(next_run_at=func.now() + HOOK_INTERVAL)
        )

    return sum(hook_queue.put(check) for check in checks)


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
