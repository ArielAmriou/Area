"""Queries on the workflows table. The workflows module is the only one that queries it.

Every function takes the session as a parameter: the caller opens and
commits the transaction.
"""

from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.node import Node
from app.models.workflow import Workflow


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


def replace_workflow_nodes(
    db: Session, workflow_id: int, nodes: Sequence[tuple[str, dict[str, Any]]]
) -> list[Node]:
    """Replace all the nodes of the workflow by `nodes` (type, params), in order.

    Positions are numbered from 0. The caller commits.
    """
    db.execute(delete(Node).where(Node.workflow_id == workflow_id))
    new_nodes = [
        Node(workflow_id=workflow_id, position=position, type=type_, params=params)
        for position, (type_, params) in enumerate(nodes)
    ]
    db.add_all(new_nodes)
    db.flush()
    return new_nodes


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


def get_workflow_nodes(db: Session, workflow_id: int) -> Sequence[Node]:
    """The REAction nodes of the workflow, in execution order (position)."""
    return db.scalars(
        select(Node).where(Node.workflow_id == workflow_id).order_by(Node.position)
    ).all()
