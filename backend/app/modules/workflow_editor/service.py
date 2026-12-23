from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.hook import Hook
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.hooks import get_workflow_hook, remove_workflow_hook, set_workflow_hook
from app.modules.workflows import get_workflow_graph, update_workflow

from .schemas import WorkflowSave

Graph = tuple[list[Node], list[Edge]]


def save_workflow(
    db: Session, workflow: Workflow, body: WorkflowSave
) -> tuple[Graph, Hook | None]:
    """Apply the whole update and return the new nodes and edges and the action's hook.

    Raises `InvalidActionError` or `InvalidGraphError` if the body is wrong.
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
    graph = update_workflow(db, workflow, body)
    return graph, hook


def load_workflow(db: Session, workflow: Workflow) -> tuple[Graph, Hook | None]:
    """The nodes and edges of the workflow and its action's hook (if any)."""
    nodes, edges = get_workflow_graph(db, workflow.id)
    return (list(nodes), list(edges)), get_workflow_hook(db, workflow.id)
