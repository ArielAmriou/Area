from collections.abc import Sequence
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.hook import Hook


def get_due_hooks(db: Session, limit: int) -> Sequence[Hook]:
    """Return up to `limit` enabled hooks whose next_run_at has passed, oldest first.

    The rows are locked until the end of the caller's transaction, and rows
    already locked by another transaction are skipped (FOR UPDATE SKIP LOCKED),
    so two API processes never take the same hook.
    """
    return db.scalars(
        select(Hook)
        .where(Hook.enable, Hook.next_run_at <= func.now())
        .order_by(Hook.next_run_at)
        .limit(limit)
        .with_for_update(skip_locked=True)
    ).all()


def postpone_hooks(db: Session, hook_ids: Sequence[int], delay: timedelta) -> None:
    """Set next_run_at to now() + `delay` for the given hooks."""
    db.execute(
        update(Hook).where(Hook.id.in_(hook_ids)).values(next_run_at=func.now() + delay)
    )
