import time
from datetime import timedelta

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert

from app.core.database import SessionLocal
from app.models.hook import Hook
from app.models.job import Job, JobKind

TICK_SECONDS = 5
HOOK_INTERVAL = timedelta(minutes=1)
BATCH_SIZE = 500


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


def main() -> None:
    while True:
        schedule_due_hooks()
        time.sleep(TICK_SECONDS)


if __name__ == "__main__":
    main()
