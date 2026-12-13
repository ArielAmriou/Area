from sqlalchemy.orm import Session

from app.models.hook import Hook
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.hooks import get_workflow_hook, remove_workflow_hook, set_workflow_hook
from app.modules.workflows import get_workflow_nodes, update_workflow

from .schemas import WorkflowSave


def save_workflow(
    db: Session, workflow: Workflow, body: WorkflowSave
) -> tuple[list[Node], Hook | None]:
    """Apply the whole update and return the new nodes and the action's hook.

    Raises `InvalidActionError` or `InvalidReactionError` if the body is wrong.
    Part of the update may already be in the session then: the caller must roll
    back. Otherwise the caller commits, and everything is saved at once.
    """
    hook: Hook | None
    if "action" not in body.model_fields_set:
        hook = get_workflow_hook(db, workflow.id)
    elif body.action is None:
        remove_workflow_hook(db, workflow.id)
        hook = None
    else:
        hook = set_workflow_hook(db, workflow.id, body.action)
    nodes = update_workflow(db, workflow, body)
    return nodes, hook


def load_workflow(db: Session, workflow: Workflow) -> tuple[list[Node], Hook | None]:
    """The REAction nodes of the workflow, in order, and its action's hook (if any)."""
    return list(get_workflow_nodes(db, workflow.id)), get_workflow_hook(db, workflow.id)
