"""Queries on the workflows table. The workflows module is the only one that queries it.

Every function takes the session as a parameter: the caller opens and
commits the transaction.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workflow import Workflow


def get_workflow_user_id(db: Session, workflow_id: int) -> int | None:
    """The id of the user who owns the workflow, or None if it does not exist."""
    return db.scalar(select(Workflow.user_id).where(Workflow.id == workflow_id))
