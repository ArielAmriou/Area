"""Workflow execution: runs a workflow's REAction nodes for one event.

The hooks module detects the events and calls run_workflow() once per event.
Everything about a run (the nodes, their order, and later the execution
history) belongs here, not in the hooks module.
"""

import asyncio
import datetime as dt
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.connectors import StopWorkflow, run_reaction, validate_reaction

from .repository import get_workflow, get_workflow_nodes, replace_workflow_nodes
from .schemas import WorkflowUpdate


class InvalidReactionError(ValueError):
    """A REAction of an update is unknown or has invalid parameters."""

    def __init__(self, index: int, message: str) -> None:
        super().__init__(message)
        self.index = index
        self.message = message


def update_workflow(
    db: Session, workflow: Workflow, update: WorkflowUpdate
) -> list[Node]:
    """Apply an update: name, switch, and the REActions, which replace the old ones.

    Every REAction is checked first: if one is invalid, `InvalidReactionError`
    is raised and nothing has changed. The caller commits.
    """
    for index, reaction in enumerate(update.reactions):
        try:
            validate_reaction(reaction.type, reaction.params)
        except ValidationError as error:
            first = error.errors()[0]
            where = ".".join(str(part) for part in first["loc"])
            raise InvalidReactionError(index, f"{where}: {first['msg']}") from None
        except ValueError as error:
            raise InvalidReactionError(index, str(error)) from None

    workflow.name = update.name
    if update.enable is not None:
        workflow.enable = update.enable
    workflow.updated_at = dt.datetime.now(dt.UTC)  # the nodes changed too
    return replace_workflow_nodes(
        db, workflow.id, [(r.type, r.params) for r in update.reactions]
    )


def run_workflow(
    workflow_id: int,
    event: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
    *,
    ignore_switch: bool = False,
) -> None:
    """Run the workflow's REAction nodes once for `event`, in position order.

    The nodes are loaded first, and the REActions run with no database
    connection open, since they call external services. Does nothing if the
    workflow was deleted, has no node, or is turned off (unless
    `ignore_switch`: a manual run works on a workflow that is off).
    """
    with session_factory() as db:
        workflow = get_workflow(db, workflow_id)
        if workflow is None or not (workflow.enable or ignore_switch):
            return
        user_id = workflow.user_id
        nodes = [
            (node.type, dict(node.params))
            for node in get_workflow_nodes(db, workflow_id)
        ]
    if nodes:
        asyncio.run(_run_nodes(nodes, user_id, event))


def manual_event() -> dict[str, Any]:
    """The event of a manual run. Like a timer event, it says when it fired (UTC)."""
    return {"trigger": "manual", "fired_at": dt.datetime.now(dt.UTC).isoformat()}


async def _run_nodes(
    nodes: list[tuple[str, dict[str, Any]]],
    user_id: int,
    event: dict[str, Any],
) -> None:
    """Run the nodes in order: each one gets the output of the one before.

    The first node gets the event. A failing node stops the rest of the chain,
    since the next nodes depend on its output. A condition node (`logic.if`)
    that is false stops it too, with `StopWorkflow`: that is not a failure.
    """
    previous: dict[str, Any] = event
    for reaction, params in nodes:
        try:
            previous = await run_reaction(reaction, params, user_id, previous)
        except StopWorkflow:
            break
        except Exception:  # noqa: BLE001 - TODO: log it once logging is added
            break
