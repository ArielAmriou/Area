"""Workflow execution: runs a workflow's REAction nodes for one event.

The hooks module detects the events and calls run_workflow() once per event.
Everything about a run (the nodes, their order, and later the execution
history) belongs here, not in the hooks module.
"""

import asyncio
import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.models.edge import DEFAULT_BRANCH, Edge
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.connectors import (
    reaction_branches,
    referenced_nodes,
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
    check_graph(
        update.nodes,
        update.edges,
        validate_reaction,
        reaction_branches,
        referenced_nodes,
    )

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


@dataclass(frozen=True)
class _Tree:
    """What a run needs, loaded before any REAction runs.

    `nodes`: node id -> (ref, type, params). `children`: (parent node id, or None
    for the trigger, and branch) -> the ids of the nodes hanging from it, in
    edge order.
    """

    nodes: dict[int, tuple[str, str, dict[str, Any]]]
    """node id -> (ref, type, params)"""
    children: dict[tuple[int | None, str], list[int]]


def _load_tree(nodes: Sequence[Node], edges: Sequence[Edge]) -> _Tree:
    children: dict[tuple[int | None, str], list[int]] = {}
    for edge in edges:
        children.setdefault((edge.source_node_id, edge.branch), []).append(
            edge.target_node_id
        )
    return _Tree(
        nodes={node.id: (node.ref, node.type, dict(node.params)) for node in nodes},
        children=children,
    )


def run_workflow(
    workflow_id: int,
    event: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
    *,
    ignore_switch: bool = False,
) -> None:
    """Run the workflow's tree of REAction nodes once for `event`.

    The nodes and edges are loaded first, and the REActions run with no
    database connection open, since they call external services. Does nothing
    if the workflow was deleted, has no node, or is turned off (unless
    `ignore_switch`: a manual run works on a workflow that is off).
    """
    with session_factory() as db:
        workflow = get_workflow(db, workflow_id)
        if workflow is None or not (workflow.enable or ignore_switch):
            return
        user_id = workflow.user_id
        tree = _load_tree(*get_workflow_graph(db, workflow_id))
    if tree.nodes:
        asyncio.run(_run_tree(tree, user_id, event))


def manual_event() -> dict[str, Any]:
    """The event of a manual run. Like a timer event, it says when it fired (UTC)."""
    return {"trigger": "manual", "fired_at": dt.datetime.now(dt.UTC).isoformat()}


async def _run_tree(tree: _Tree, user_id: int, event: dict[str, Any]) -> None:
    """Run every node from the trigger on: each one gets the output of its parent.

    Each node also gets the event (`{{trigger.name}}`) and the outputs of the
    nodes above it in the tree, by ref (`{{nodes.<ref>.name}}`).

    The nodes hanging from the trigger get the event. After a node, only the
    nodes on the branch it took run; a branch with no node, or no branch at all
    (a false `logic.if`), ends that path. Sibling nodes run in parallel. A failing node
    stops its own subtree only, since the nodes below depend on its output.
    """

    async def run_from(
        node_id: int, previous: dict[str, Any], above: dict[str, dict[str, Any]]
    ) -> None:
        if node_id not in tree.nodes:
            return
        ref, reaction, params = tree.nodes[node_id]
        try:
            result = await run_reaction(
                reaction, params, user_id, previous, trigger=event, nodes=above
            )
        except Exception:  # noqa: BLE001 - TODO: log it once logging is added
            return
        if result.branch is not None:
            # A new dict: the siblings of this node must not see its output.
            below = {**above, ref: result.output}
            await run_children(node_id, result.branch, result.output, below)

    async def run_children(
        parent: int | None,
        branch: str,
        output: dict[str, Any],
        above: dict[str, dict[str, Any]],
    ) -> None:
        children = tree.children.get((parent, branch), [])
        await asyncio.gather(
            *(run_from(child, output, above) for child in children),
            return_exceptions=True,
        )

    await run_children(None, DEFAULT_BRANCH, event, {})
