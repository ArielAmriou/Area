"""Hook scheduling: puts every hook that is due in the in-memory hook queue.

schedule_due_hooks() is run every few seconds by the app scheduler
(app/core/scheduler.py).
"""

from datetime import timedelta

from app.core.database import SessionLocal

from .hook_queue import HookCheck, hook_queue
from .repository import get_due_hooks, postpone_hooks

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
        hooks = get_due_hooks(db, limit=BATCH_SIZE)
        if not hooks:
            return 0
        checks = [HookCheck(hook_id=h.id, workflow_id=h.workflow_id) for h in hooks]

        postpone_hooks(db, [check.hook_id for check in checks], HOOK_INTERVAL)

    return sum(hook_queue.put(check) for check in checks)
