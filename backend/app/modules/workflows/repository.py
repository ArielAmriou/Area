"""Queries on the workflows table. The workflows module is the only one that queries it.

Every function takes the session as a parameter: the caller opens and
commits the transaction.
"""

import datetime as dt
from collections.abc import Iterable, Sequence
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.node import Node
from app.models.workflow import (
    RunTrigger,
    StepStatus,
    Workflow,
    WorkflowArchive,
    WorkflowRunStep,
    WorkflowStatus,
)


def create_workflow(db: Session, user_id: int, name: str) -> Workflow:
    """Add a workflow for the user to the session (the caller commits)."""
    workflow = Workflow(user_id=user_id, name=name)
    db.add(workflow)
    db.flush()
    return workflow


def get_user_workflow(db: Session, user_id: int, workflow_id: int) -> Workflow | None:
    """The workflow, only if it belongs to the user."""
    return db.scalar(
        select(Workflow).where(Workflow.id == workflow_id, Workflow.user_id == user_id)
    )


NodeSpec = tuple[str, str, dict[str, Any]]
"""A node to save: its ref, its type and its params."""

EdgeSpec = tuple[str | None, str, str]
"""An edge to save: source ref (None for the trigger), target ref and branch."""


def replace_workflow_graph(
    db: Session,
    workflow_id: int,
    nodes: Sequence[NodeSpec],
    edges: Sequence[EdgeSpec],
) -> tuple[list[Node], list[Edge]]:
    """Replace all the nodes and edges of the workflow.

    The edges name their nodes by ref. Every ref must be one of `nodes`: the
    caller checks the graph first. The caller commits.
    """
    db.execute(delete(Edge).where(Edge.workflow_id == workflow_id))
    db.execute(delete(Node).where(Node.workflow_id == workflow_id))
    new_nodes = [
        Node(workflow_id=workflow_id, ref=ref, type=type_, params=params)
        for ref, type_, params in nodes
    ]
    db.add_all(new_nodes)
    db.flush()
    ids = {node.ref: node.id for node in new_nodes}
    new_edges = [
        Edge(
            workflow_id=workflow_id,
            source_node_id=None if source is None else ids[source],
            target_node_id=ids[target],
            branch=branch,
        )
        for source, target, branch in edges
    ]
    db.add_all(new_edges)
    db.flush()
    return new_nodes, new_edges


def delete_workflow(db: Session, workflow: Workflow) -> None:
    """Delete the workflow with its nodes, its edges and its run history.

    The hook of the workflow belongs to the hooks module: delete it there first.
    The rows are deleted here, not left to the database cascade, so it works on
    every database. The caller commits.
    """
    db.execute(delete(Edge).where(Edge.workflow_id == workflow.id))
    db.execute(delete(Node).where(Node.workflow_id == workflow.id))
    runs = select(WorkflowArchive.id).where(WorkflowArchive.workflow_id == workflow.id)
    db.execute(delete(WorkflowRunStep).where(WorkflowRunStep.run_id.in_(runs)))
    db.execute(
        delete(WorkflowArchive).where(WorkflowArchive.workflow_id == workflow.id)
    )
    db.delete(workflow)
    db.flush()


def get_workflow(db: Session, workflow_id: int) -> Workflow | None:
    """The workflow `workflow_id`, or None if it does not exist."""
    return db.get(Workflow, workflow_id)


def get_workflow_user_id(db: Session, workflow_id: int) -> int | None:
    """The id of the user who owns the workflow, or None if it does not exist."""
    return db.scalar(select(Workflow.user_id).where(Workflow.id == workflow_id))


def get_user_workflows(
    db: Session, user_id: int, skip: int = 0, limit: int = 100
) -> Sequence[Workflow]:
    """The workflows owned by the user, ordered by id."""
    return db.scalars(
        select(Workflow)
        .where(Workflow.user_id == user_id)
        .order_by(Workflow.id)
        .offset(skip)
        .limit(limit)
    ).all()


def get_workflow_graph(
    db: Session, workflow_id: int
) -> tuple[Sequence[Node], Sequence[Edge]]:
    """The nodes and the edges of the workflow, each ordered by id."""
    nodes = db.scalars(
        select(Node).where(Node.workflow_id == workflow_id).order_by(Node.id)
    ).all()
    edges = db.scalars(
        select(Edge).where(Edge.workflow_id == workflow_id).order_by(Edge.id)
    ).all()
    return nodes, edges


def start_run(
    db: Session, workflow_id: int, trigger: RunTrigger, event: dict[str, Any]
) -> int:
    """Add a `running` run of the workflow and return its id. The caller commits."""
    run = WorkflowArchive(
        workflow_id=workflow_id,
        trigger=trigger,
        event=event,
        start_at=dt.datetime.now(dt.UTC),
    )
    db.add(run)
    db.flush()
    return run.id


def finish_run(db: Session, run_id: int, status: WorkflowStatus) -> None:
    """Close the run with its final status. The caller commits."""
    db.execute(
        update(WorkflowArchive)
        .where(WorkflowArchive.id == run_id)
        .values(status=status, end_at=dt.datetime.now(dt.UTC))
    )


def start_step(db: Session, run_id: int, node_ref: str, node_type: str) -> int:
    """Add a `running` step for a node that starts and return its id. The caller commits."""
    step = WorkflowRunStep(
        run_id=run_id,
        node_ref=node_ref,
        type=node_type,
        start_at=dt.datetime.now(dt.UTC),
    )
    db.add(step)
    db.flush()
    return step.id


def finish_step(
    db: Session,
    step_id: int,
    status: StepStatus,
    *,
    branch: str | None = None,
    output: dict[str, Any] | None = None,
    error: str | None = None,
) -> None:
    """Close the step with how the node went. The caller commits."""
    db.execute(
        update(WorkflowRunStep)
        .where(WorkflowRunStep.id == step_id)
        .values(
            status=status,
            branch=branch,
            output=output,
            error=error,
            end_at=dt.datetime.now(dt.UTC),
        )
    )


def add_skipped_steps(
    db: Session, run_id: int, nodes: Iterable[tuple[str, str]]
) -> None:
    """Add a `skipped` step for each (ref, type) of a node that did not run.

    The caller commits.
    """
    db.add_all(
        WorkflowRunStep(
            run_id=run_id, node_ref=ref, type=node_type, status=StepStatus.SKIPPED
        )
        for ref, node_type in nodes
    )


def mark_running_runs_dead(db: Session, error: str) -> int:
    """Set every `running` run to `dead`, and its `running` steps to `failed`.

    Only safe when no run can be going on, such as when the app starts: there
    is a single API process (ADR-0009). Returns the number of runs marked. The
    caller commits.
    """
    now = dt.datetime.now(dt.UTC)
    running = select(WorkflowArchive.id).where(
        WorkflowArchive.status == WorkflowStatus.RUNNING
    )
    db.execute(
        update(WorkflowRunStep)
        .where(
            WorkflowRunStep.run_id.in_(running),
            WorkflowRunStep.status == StepStatus.RUNNING,
        )
        .values(status=StepStatus.FAILED, error=error, end_at=now)
    )
    result = db.execute(
        update(WorkflowArchive)
        .where(WorkflowArchive.status == WorkflowStatus.RUNNING)
        .values(status=WorkflowStatus.DEAD, end_at=now)
    )
    return result.rowcount  # type: ignore[attr-defined]


def get_workflow_runs(
    db: Session, workflow_id: int, skip: int = 0, limit: int = 20
) -> Sequence[WorkflowArchive]:
    """The runs of the workflow, newest first."""
    return db.scalars(
        select(WorkflowArchive)
        .where(WorkflowArchive.workflow_id == workflow_id)
        .order_by(WorkflowArchive.start_at.desc(), WorkflowArchive.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()


def get_workflow_run(
    db: Session, workflow_id: int, run_id: int
) -> WorkflowArchive | None:
    """The run, only if it is a run of the workflow."""
    return db.scalar(
        select(WorkflowArchive).where(
            WorkflowArchive.id == run_id, WorkflowArchive.workflow_id == workflow_id
        )
    )


def get_run_steps(db: Session, run_id: int) -> Sequence[WorkflowRunStep]:
    """The steps of the run, in the order they were saved.

    A step is saved when its node starts, and the skipped ones at the end of
    the run: this is the order the nodes started, then the skipped nodes.
    """
    return db.scalars(
        select(WorkflowRunStep)
        .where(WorkflowRunStep.run_id == run_id)
        .order_by(WorkflowRunStep.id)
    ).all()
