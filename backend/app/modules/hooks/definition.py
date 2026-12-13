"""Set or remove the action (hook) of a workflow.

Used when a user saves a workflow. Scheduling and checking are in `service.py`.
"""

import datetime as dt

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.hook import Hook
from app.modules.connectors import next_run_at

from .repository import (
    add_hook,
    delete_workflow_hooks,
    get_workflow_hook,
)
from .schemas import ActionNode


class InvalidActionError(ValueError):
    """The action is unknown, has invalid parameters, or would never run."""


def set_workflow_hook(db: Session, workflow_id: int, action: ActionNode) -> Hook:
    """Give the workflow this action, replacing its current one.

    If the workflow already has exactly this action, its hook is kept as it is
    (its state and its start date are not reset). Otherwise the old hook is
    replaced by a new one that first runs at the action's next run.

    Raises `InvalidActionError` if the key is unknown, the params are invalid,
    or the action would never run (a `timer.once` already in the past).
    Nothing is written in that case. The caller commits.
    """
    current = get_workflow_hook(db, workflow_id)
    if current is not None and (current.type, current.params) == (
        action.type,
        action.params,
    ):
        return current

    now = dt.datetime.now(dt.UTC)
    try:
        first_run = next_run_at(action.type, action.params, now, created_at=now)
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise InvalidActionError(f"{where}: {first['msg']}") from None
    except ValueError as error:
        raise InvalidActionError(str(error)) from None
    if first_run is None:
        raise InvalidActionError("this action would never run: its date is past")

    delete_workflow_hooks(db, workflow_id)
    return add_hook(db, workflow_id, action.type, action.params, first_run)


def remove_workflow_hook(db: Session, workflow_id: int) -> None:
    """Remove the action of the workflow: it will not be triggered any more."""
    delete_workflow_hooks(db, workflow_id)
