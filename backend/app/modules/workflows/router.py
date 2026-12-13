from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.dependencies import CurrentUser, DbSession
from app.models.workflow import Workflow

from .repository import create_workflow, get_user_workflow, get_user_workflows
from .schemas import (
    ReactionNode,
    WorkflowCreate,
    WorkflowDetail,
    WorkflowRead,
    WorkflowUpdate,
)
from .service import InvalidReactionError, update_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("/", response_model=list[WorkflowRead])
def list_my_workflows(
    current_user: CurrentUser,
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> Sequence[Workflow]:
    """The workflows of the logged-in user, ordered by id.

    The user comes from the token: the client never sends an email or an id, so
    nobody can read the workflows of someone else.
    """
    return get_user_workflows(db, current_user.id, skip=skip, limit=limit)


@router.post("/", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
def create_my_workflow(
    body: WorkflowCreate, current_user: CurrentUser, db: DbSession
) -> Workflow:
    """Create an empty workflow for the logged-in user.

    The owner comes from the token, never from the body. The REActions are added
    later, when the workflow is updated.
    """
    workflow = create_workflow(db, current_user.id, body.name)
    db.commit()
    db.refresh(workflow)
    return workflow


@router.put("/{workflow_id}", response_model=WorkflowDetail)
def update_my_workflow(
    workflow_id: int, body: WorkflowUpdate, current_user: CurrentUser, db: DbSession
) -> WorkflowDetail:
    """Update a workflow of the logged-in user: name, switch and REActions.

    The REActions of the body replace all the old ones, in the order given: send
    the whole list, not only what changed. A workflow of someone else is
    answered like one that does not exist (`404`). If a REAction is unknown or
    its JSON is invalid, the answer is `422` and nothing is changed.
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    try:
        nodes = update_workflow(db, workflow, body)
    except InvalidReactionError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [{"loc": ["body", "reactions", error.index], "msg": error.message}],
        ) from None
    db.commit()
    db.refresh(workflow)
    return WorkflowDetail(
        **WorkflowRead.model_validate(workflow).model_dump(),
        reactions=[ReactionNode(type=n.type, params=n.params) for n in nodes],
    )
