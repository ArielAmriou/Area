from fastapi import APIRouter, HTTPException, status

from app.dependencies import CurrentUser, DbSession
from app.models.hook import Hook
from app.models.workflow import Workflow
from app.modules.hooks import ActionNode, InvalidActionError, remove_workflow_hook
from app.modules.workflows import (
    InvalidGraphError,
    WorkflowRead,
    delete_workflow,
    get_user_workflow,
    graph_to_schema,
)

from .schemas import WorkflowFull, WorkflowSave
from .service import Graph, load_workflow, save_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _full(workflow: Workflow, graph: Graph, hook: Hook | None) -> WorkflowFull:
    nodes, edges = graph_to_schema(*graph)
    return WorkflowFull(
        **WorkflowRead.model_validate(workflow).model_dump(),
        nodes=nodes,
        edges=edges,
        action=ActionNode(type=hook.type, params=hook.params) if hook else None,
    )


@router.get("/{workflow_id}", response_model=WorkflowFull)
def read_my_workflow(
    workflow_id: int, current_user: CurrentUser, db: DbSession
) -> WorkflowFull:
    """A whole workflow of the logged-in user: its action, its nodes and its edges.

    A workflow of someone else is answered like one that does not exist (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    graph, hook = load_workflow(db, workflow)
    return _full(workflow, graph, hook)


@router.put("/{workflow_id}", response_model=WorkflowFull)
def save_my_workflow(
    workflow_id: int, body: WorkflowSave, current_user: CurrentUser, db: DbSession
) -> WorkflowFull:
    """Save a workflow of the logged-in user: name, switch, action, nodes and edges.

    The nodes and edges of the body replace all the old ones: send the whole
    graph, not only what changed. It must be a tree that starts at the trigger
    (an edge with `"source": "trigger"`): every node has exactly one parent, and
    an edge leaves from a branch its source has (`branches` in `GET /reactions`).
    `action` is optional: missing keeps the current one, `null` removes it, a
    value replaces it. To only rename or turn on/off, use `PATCH`. A workflow of
    someone else is answered like one that does not exist (`404`). If the action,
    a node or an edge is wrong, the answer is `422` with its place in `loc`, and
    nothing is changed.
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    try:
        graph, hook = save_workflow(db, workflow, body)
    except InvalidActionError as error:
        db.rollback()
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [{"loc": ["body", "action"], "msg": str(error)}],
        ) from None
    except InvalidGraphError as error:
        db.rollback()
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [{"loc": ["body", error.field, error.index], "msg": error.message}],
        ) from None
    db.commit()
    db.refresh(workflow)
    return _full(workflow, graph, hook)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_workflow(
    workflow_id: int, current_user: CurrentUser, db: DbSession
) -> None:
    """Delete a workflow of the logged-in user, with its action, nodes and edges.

    The action stops being checked at once. A workflow of someone else is
    answered like one that does not exist (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    remove_workflow_hook(db, workflow.id)
    delete_workflow(db, workflow)
    db.commit()
