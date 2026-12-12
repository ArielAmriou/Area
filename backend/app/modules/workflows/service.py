"""Workflow execution: runs a workflow's REAction nodes for one event.

The hooks module detects the events and calls run_workflow() once per event.
Everything about a run (the nodes, their order, and later the execution
history) belongs here, not in the hooks module.
"""

import asyncio
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.modules.connectors import run_reaction

from .repository import get_workflow_nodes, get_workflow_user_id


def run_workflow(
    workflow_id: int,
    event: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
) -> None:
    """Run the workflow's REAction nodes once for `event`, in position order.

    The nodes are loaded first, and the REActions run with no database
    connection open, since they call external services. Does nothing if the
    workflow was deleted or has no node.
    """
    with session_factory() as db:
        user_id = get_workflow_user_id(db, workflow_id)
        if user_id is None:
            return
        nodes = [
            (node.type, dict(node.params))
            for node in get_workflow_nodes(db, workflow_id)
        ]
    if nodes:
        asyncio.run(_run_nodes(nodes, user_id, event))


async def _run_nodes(
    nodes: list[tuple[str, dict[str, Any]]],
    user_id: int,
    event: dict[str, Any],
) -> None:
    """Run the nodes in order: each one gets the output of the one before.

    The first node gets the event. A failing node stops the rest of the chain,
    since the next nodes depend on its output.
    """
    previous: dict[str, Any] = event
    for reaction, params in nodes:
        try:
            previous = await run_reaction(reaction, params, user_id, previous)
        except Exception:  # noqa: BLE001 - TODO: log it once logging is added
            break
