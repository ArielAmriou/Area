"""Queries on the workflows table. The workflows module is the only one that queries it.

Every function takes the session as a parameter: the caller opens and
commits the transaction.
"""

from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.node import Node
from app.models.workflow import Workflow, WorkflowArchive, WorkflowRunStep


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
