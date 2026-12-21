"""Workflow execution: runs a workflow's REAction nodes for one event.

The hooks module detects the events and calls run_workflow() once per event.
Everything about a run (the nodes, their order, and later the execution
history) belongs here, not in the hooks module.
"""

import asyncio
import datetime as dt
from collections.abc import Sequence
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.models.edge import DEFAULT_BRANCH, Edge
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.connectors import StopWorkflow, run_reaction, validate_reaction

from .repository import get_workflow, get_workflow_graph, replace_workflow_graph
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
    nodes, edges = _list_to_chain([(r.type, r.params) for r in update.reactions])
    new_nodes, _ = replace_workflow_graph(db, workflow.id, nodes, edges)
    return new_nodes


# Until the save format moves to nodes + edges (ADR-0015), the REActions arrive
# as a list: it is stored as a chain trigger -> n0 -> n1 -> ..., and read back
# by walking that chain.

CONDITION = "logic.if"
"""Its next node hangs from its `true` branch, so a false condition stops the chain."""


def _list_to_chain(
    reactions: list[tuple[str, dict[str, Any]]],
) -> tuple[list[tuple[str, str, dict[str, Any]]], list[tuple[str | None, str, str]]]:
    """The nodes (`n0`, `n1`...) and the edges of a chain, in list order."""
    nodes = [(f"n{i}", type_, params) for i, (type_, params) in enumerate(reactions)]
    edges: list[tuple[str | None, str, str]] = []
    for i, (_, type_, _) in enumerate(nodes):
        if i == 0:
            edges.append((None, "n0", DEFAULT_BRANCH))
            continue
        before = nodes[i - 1][1]
        branch = "true" if before == CONDITION else DEFAULT_BRANCH
        edges.append((f"n{i - 1}", f"n{i}", branch))
    return nodes, edges


def _walk_chain(nodes: Sequence[Node], edges: Sequence[Edge]) -> list[Node]:
    """The nodes from the trigger on, following the first edge out of each node."""
    by_id = {node.id: node for node in nodes}
    next_of: dict[int | None, int] = {}
    for edge in edges:
        next_of.setdefault(edge.source_node_id, edge.target_node_id)
    chain: list[Node] = []
    current = next_of.get(None)
    while current is not None and current in by_id and len(chain) < len(nodes):
        chain.append(by_id[current])
        current = next_of.get(current)
    return chain


def get_workflow_nodes(db: Session, workflow_id: int) -> list[Node]:
    """The REAction nodes of the workflow, in execution order."""
    return _walk_chain(*get_workflow_graph(db, workflow_id))


def run_workflow(
    workflow_id: int,
    event: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
) -> None:
    """Run the workflow's REAction nodes once for `event`, in position order.

    The nodes are loaded first, and the REActions run with no database
    connection open, since they call external services. Does nothing if the
    workflow was deleted, is turned off or has no node.
    """
    with session_factory() as db:
        workflow = get_workflow(db, workflow_id)
        if workflow is None or not workflow.enable:
            return
        user_id = workflow.user_id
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
