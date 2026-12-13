"""Queries on the hooks table. The hooks module is the only one that queries it.

Every function takes the session as a parameter: the caller opens and
commits the transaction.
"""

from collections.abc import Collection, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.models.hook import Hook


def get_due_hooks(
    db: Session, limit: int, exclude_ids: Collection[int] = ()
) -> Sequence[Hook]:
    """Up to `limit` enabled hooks whose next_run_at has passed, oldest first.

    `exclude_ids` skips hooks that are already queued. A NULL next_run_at
    (nothing left to run) is never due.
    """
    query = select(Hook).where(Hook.enable, Hook.next_run_at <= func.now())
    if exclude_ids:
        query = query.where(Hook.id.not_in(exclude_ids))
    return db.scalars(query.order_by(Hook.next_run_at).limit(limit)).all()


def get_hook(db: Session, hook_id: int) -> Hook | None:
    """The hook with this id, or None if it was deleted."""
    return db.get(Hook, hook_id)


def save_hook_run(
    db: Session,
    hook_id: int,
    state: dict[str, Any],
    next_run_at: datetime | None,
) -> None:
    """Save the result of a check: the new state and the next run (None: never)."""
    db.execute(
        update(Hook)
        .where(Hook.id == hook_id)
        .values(state=state, next_run_at=next_run_at)
    )


def get_workflow_hook(db: Session, workflow_id: int) -> Hook | None:
    """The hook (action) of the workflow, or None if it has none."""
    return db.scalar(select(Hook).where(Hook.workflow_id == workflow_id).limit(1))


def delete_workflow_hooks(db: Session, workflow_id: int) -> None:
    """Delete every hook of the workflow."""
    db.execute(delete(Hook).where(Hook.workflow_id == workflow_id))


def add_hook(
    db: Session,
    workflow_id: int,
    type_: str,
    params: dict[str, Any],
    next_run_at: datetime | None,
) -> Hook:
    """Add a hook to the session (the caller commits)."""
    hook = Hook(
        workflow_id=workflow_id, type=type_, params=params, next_run_at=next_run_at
    )
    db.add(hook)
    db.flush()
    return hook
