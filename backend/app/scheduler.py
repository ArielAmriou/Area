"""Hook scheduler: queues a check job for every hook that is due.

APScheduler runs schedule_due_hooks() every TICK_SECONDS inside the API
process (started and stopped by the FastAPI lifespan in app/main.py).
"""

from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert

from app.core.database import SessionLocal
from app.models.hook import Hook
from app.models.job import Job, JobKind

TICK_SECONDS = 5
"""Pause between two passes over the hooks table."""

HOOK_INTERVAL = timedelta(minutes=1)
"""Delay between two checks of the same hook (per-hook intervals come later)."""

BATCH_SIZE = 500
"""Most hooks handled in one transaction."""


def schedule_due_hooks() -> int:
    """Queue one check job per due hook and move its next run forward.

    Everything happens in one transaction, so a crash can neither lose a check
    nor queue it twice. Returns the number of hooks handled.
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

        db.execute(
            insert(Job)
            .values(
                [
                    {
                        "kind": JobKind.HOOK,
                        "hook_id": hook.id,
                        "workflow_id": hook.workflow_id,
                    }
                    for hook in hooks
                ]
            )
            .on_conflict_do_nothing(
                index_elements=[Job.hook_id],
                index_where=text("kind = 'hook'"),
            )
        )

        db.execute(
            update(Hook)
            .where(Hook.id.in_([hook.id for hook in hooks]))
            .values(next_run_at=func.now() + HOOK_INTERVAL)
        )
        return len(hooks)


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
