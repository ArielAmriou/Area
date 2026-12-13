from fastapi import APIRouter, HTTPException, status

from app.dependencies import CurrentUser, DbSession
from app.models.hook import Hook
from app.models.node import Node
from app.models.workflow import Workflow
from app.modules.hooks import ActionNode, InvalidActionError, remove_workflow_hook
from app.modules.workflows import (
    InvalidReactionError,
    ReactionNode,
    WorkflowRead,
    delete_workflow,
    get_user_workflow,
)

from .schemas import WorkflowFull, WorkflowSave
from .service import load_workflow, save_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _full(workflow: Workflow, nodes: list[Node], hook: Hook | None) -> WorkflowFull:
    return WorkflowFull(
        **WorkflowRead.model_validate(workflow).model_dump(),
        reactions=[ReactionNode(type=n.type, params=n.params) for n in nodes],
        action=ActionNode(type=hook.type, params=hook.params) if hook else None,
    )


@router.get("/{workflow_id}", response_model=WorkflowFull)
def read_my_workflow(
    workflow_id: int, current_user: CurrentUser, db: DbSession
) -> WorkflowFull:
    """A whole workflow of the logged-in user: its action and its REActions.

    A workflow of someone else is answered like one that does not exist (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    nodes, hook = load_workflow(db, workflow)
    return _full(workflow, nodes, hook)


@router.put("/{workflow_id}", response_model=WorkflowFull)
def save_my_workflow(
    workflow_id: int, body: WorkflowSave, current_user: CurrentUser, db: DbSession
) -> WorkflowFull:
    """Save a workflow of the logged-in user: name, switch, action and REActions.

    The REActions of the body replace all the old ones, in the order given: send
    the whole list, not only what changed. `action` is optional: missing keeps
    the current one, `null` removes it, a value replaces it. A workflow of
    someone else is answered like one that does not exist (`404`). If the action
    or a REAction is unknown or invalid, the answer is `422` and nothing is
    changed.
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    try:
        nodes, hook = save_workflow(db, workflow, body)
    except InvalidActionError as error:
        db.rollback()
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [{"loc": ["body", "action"], "msg": str(error)}],
        ) from None
    except InvalidReactionError as error:
        db.rollback()
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [{"loc": ["body", "reactions", error.index], "msg": error.message}],
        ) from None
    db.commit()
    db.refresh(workflow)
    return _full(workflow, nodes, hook)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_workflow(
    workflow_id: int, current_user: CurrentUser, db: DbSession
) -> None:
    """Delete a workflow of the logged-in user, with its action and REActions.

    The action stops being checked at once. A workflow of someone else is
    answered like one that does not exist (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    remove_workflow_hook(db, workflow.id)
    delete_workflow(db, workflow)
    db.commit()
