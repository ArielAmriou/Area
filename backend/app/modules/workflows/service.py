"""Workflow execution: runs a workflow's REAction nodes for one event.

The hooks module detects the events and calls run_workflow() once per event.
Everything about a run (the nodes, their order, and later the execution
history) belongs here, not in the hooks module.
"""

import asyncio
import datetime as dt
from collections.abc import Sequence
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.models.edge import Edge
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.connectors import (
    StopWorkflow,
    reaction_branches,
    run_reaction,
    validate_reaction,
)

from .graph import check_graph
from .repository import get_workflow, get_workflow_graph, replace_workflow_graph
from .schemas import TRIGGER, GraphEdge, GraphNode, WorkflowPatch, WorkflowUpdate


def update_workflow(
    db: Session, workflow: Workflow, update: WorkflowUpdate
) -> tuple[list[Node], list[Edge]]:
    """Apply an update: name, switch, and the nodes and edges, which replace the old ones.

    The whole graph is checked first (see `graph.py`): if a node or an edge is
    wrong, `InvalidGraphError` is raised and nothing has changed. The caller
    commits.
    """
    check_graph(update.nodes, update.edges, validate_reaction, reaction_branches)

    workflow.name = update.name
    if update.enable is not None:
        workflow.enable = update.enable
    workflow.updated_at = dt.datetime.now(dt.UTC)  # the nodes changed too
    return replace_workflow_graph(
        db,
        workflow.id,
        [(node.id, node.type, node.params) for node in update.nodes],
        [
            (None if edge.source == TRIGGER else edge.source, edge.target, edge.branch)
            for edge in update.edges
        ],
    )


def patch_workflow(workflow: Workflow, patch: WorkflowPatch) -> None:
    """Change only the fields given: the name, the switch, or both. The caller commits."""
    if patch.name is not None:
        workflow.name = patch.name
    if patch.enable is not None:
        workflow.enable = patch.enable


def graph_to_schema(
    nodes: Sequence[Node], edges: Sequence[Edge]
) -> tuple[list[GraphNode], list[GraphEdge]]:
    """The saved nodes and edges as the API shows them, with refs instead of ids."""
    refs = {node.id: node.ref for node in nodes}
    return (
        [GraphNode(id=node.ref, type=node.type, params=node.params) for node in nodes],
        [
            GraphEdge(
                source=TRIGGER
                if edge.source_node_id is None
                else refs[edge.source_node_id],
                target=refs[edge.target_node_id],
                branch=edge.branch,
            )
            for edge in edges
        ],
    )


def _walk_chain(nodes: Sequence[Node], edges: Sequence[Edge]) -> list[Node]:
    """The nodes from the trigger on, following the first edge out of each node.

    Temporary: the runner follows a single path until it walks the whole tree.
    """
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


def run_workflow(
    workflow_id: int,
    event: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
) -> None:
    """Run the workflow's REAction nodes once for `event`, from the trigger on.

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
            for node in _walk_chain(*get_workflow_graph(db, workflow_id))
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
