"""Workflow execution: runs a workflow's REAction nodes for one event.

The hooks module detects the events and calls run_workflow() once per event.
Everything about a run (the nodes, their order, and its history in
`workflows_archive` and `workflow_run_steps`) belongs here, not in the hooks
module.
"""

import asyncio
import datetime as dt
import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.models.edge import DEFAULT_BRANCH, Edge
from app.models.node import Node
from app.models.workflow import RunTrigger, StepStatus, Workflow, WorkflowStatus
from app.modules.connectors import (
    reaction_branches,
    referenced_nodes,
    run_reaction,
    validate_reaction,
)

from .graph import check_graph
from .repository import (
    add_skipped_steps,
    finish_run,
    finish_step,
    get_workflow,
    get_workflow_graph,
    mark_running_runs_dead,
    replace_workflow_graph,
    start_run,
    start_step,
)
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


MAX_OUTPUT_BYTES = 16_384
"""Largest node output saved in a step, as JSON. A larger one is replaced by a note."""

MAX_ERROR_CHARS = 2_000
"""Longest error message saved in a step."""


def run_workflow(
    workflow_id: int,
    event: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
    *,
    ignore_switch: bool = False,
    trigger: RunTrigger = RunTrigger.HOOK,
) -> None:
    """Run the workflow's tree of REAction nodes once for `event`, and record it.

    The nodes and edges are loaded, and the run is saved as `running`, in one
    transaction. The REActions then run with no database connection held,
    since they call external services: each step is saved in its own short
    transaction when its node starts and when it ends, so the history shows
    the run while it goes. At the end, the nodes that never ran are saved as
    `skipped` and the run is closed: `failed` if a node failed, else `success`.

    Does nothing, and records nothing, if the workflow was deleted, has no
    node, or is turned off (unless `ignore_switch`: a manual run works on a
    workflow that is off). `trigger` says what started the run.
    """
    with session_factory.begin() as db:
        workflow = get_workflow(db, workflow_id)
        if workflow is None or not (workflow.enable or ignore_switch):
            return
        user_id = workflow.user_id
        tree = _load_tree(*get_workflow_graph(db, workflow_id))
        if not tree.nodes:
            return
        run_id = start_run(db, workflow_id, trigger, _as_json(event))

    started, failed = asyncio.run(
        _run_tree(tree, user_id, event, _History(session_factory, run_id))
    )

    with session_factory.begin() as db:
        add_skipped_steps(
            db,
            run_id,
            (tree.nodes[i][:2] for i in sorted(tree.nodes.keys() - started)),
        )
        finish_run(
            db, run_id, WorkflowStatus.FAILED if failed else WorkflowStatus.SUCCESS
        )


INTERRUPTED_ERROR = "The server stopped while this node was running."
"""The error of a step that was running when the server stopped."""


def mark_interrupted_runs(
    session_factory: sessionmaker[Session] = SessionLocal,
) -> int:
    """Mark the runs left `running` by a server that stopped as `dead`.

    Called when the app starts, before the workers: no run can be going on
    yet, so a `running` run is one the last process never finished. Its
    running steps become `failed`. Returns the number of runs marked.
    """
    with session_factory.begin() as db:
        return mark_running_runs_dead(db, INTERRUPTED_ERROR)


def manual_event() -> dict[str, Any]:
    """The event of a manual run. Like a timer event, it says when it fired (UTC)."""
    return {"trigger": "manual", "fired_at": dt.datetime.now(dt.UTC).isoformat()}


@dataclass(frozen=True)
class _History:
    """Saves the steps of one run, each in its own transaction.

    These calls are synchronous and run inside the run's event loop. This loop
    belongs to the worker thread (or background task) of this run only, and
    each write is short, so this delays only the nodes of this run.
    """

    session_factory: sessionmaker[Session]
    run_id: int

    def start(self, ref: str, node_type: str) -> int:
        with self.session_factory.begin() as db:
            return start_step(db, self.run_id, ref, node_type)

    def success(self, step_id: int, branch: str | None, output: dict[str, Any]) -> None:
        with self.session_factory.begin() as db:
            finish_step(
                db,
                step_id,
                StepStatus.SUCCESS,
                branch=branch,
                output=_capped_output(output),
            )

    def failure(self, step_id: int, error: Exception) -> None:
        message = f"{type(error).__name__}: {error}"[:MAX_ERROR_CHARS]
        with self.session_factory.begin() as db:
            finish_step(db, step_id, StepStatus.FAILED, error=message)


def _as_json(value: dict[str, Any]) -> dict[str, Any]:
    """`value` with only JSON types: anything else (a date...) becomes a string."""
    result: dict[str, Any] = json.loads(json.dumps(value, default=str))
    return result


def _capped_output(output: dict[str, Any]) -> dict[str, Any]:
    """The output as JSON, or a note with its size if it is over MAX_OUTPUT_BYTES."""
    text = json.dumps(output, default=str)
    size = len(text.encode())
    if size > MAX_OUTPUT_BYTES:
        return {"truncated": True, "size": size}
    result: dict[str, Any] = json.loads(text)
    return result


async def _run_tree(
    tree: _Tree, user_id: int, event: dict[str, Any], history: _History
) -> tuple[set[int], bool]:
    """Run every node from the trigger on: each one gets the output of its parent.

    Each node also gets the event (`{{trigger.name}}`) and the outputs of the
    nodes above it in the tree, by ref (`{{nodes.<ref>.name}}`).

    The nodes hanging from the trigger get the event. After a node, only the
    nodes on the branch it took run; a branch with no node, or no branch at all
    (a false `logic.if`), ends that path. Sibling nodes run in parallel. A failing node
    stops its own subtree only, since the nodes below depend on its output.

    Each node is saved in `history` when it starts and when it ends. Returns
    the ids of the nodes that started, and whether one of them failed.
    """
    started: set[int] = set()
    failed = False

    async def run_from(
        node_id: int, previous: dict[str, Any], above: dict[str, dict[str, Any]]
    ) -> None:
        nonlocal failed
        if node_id not in tree.nodes:
            return
        ref, reaction, params = tree.nodes[node_id]
        started.add(node_id)
        step_id = history.start(ref, reaction)
        try:
            result = await run_reaction(
                reaction, params, user_id, previous, trigger=event, nodes=above
            )
        except Exception as error:  # noqa: BLE001 - TODO: log it once logging is added
            failed = True
            history.failure(step_id, error)
            return
        history.success(step_id, result.branch, result.output)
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
    return started, failed
