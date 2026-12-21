from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.dependencies import CurrentUser, DbSession
from app.models.workflow import Workflow

from .repository import create_workflow, get_user_workflow, get_user_workflows
from .schemas import WorkflowCreate, WorkflowPatch, WorkflowRead
from .service import patch_workflow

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

    The owner comes from the token, never from the body. The action and the
    REActions are set later, when the workflow is saved (`PUT /workflows/{id}`,
    in the `workflow_editor` module).
    """
    workflow = create_workflow(db, current_user.id, body.name)
    db.commit()
    db.refresh(workflow)
    return workflow


@router.patch("/{workflow_id}", response_model=WorkflowRead)
def patch_my_workflow(
    workflow_id: int, body: WorkflowPatch, current_user: CurrentUser, db: DbSession
) -> Workflow:
    """Rename a workflow of the logged-in user or turn it on or off.

    Only the fields sent change: the action, the nodes and the edges are kept.
    A workflow of someone else is answered like one that does not exist (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    patch_workflow(workflow, body)
    db.commit()
    db.refresh(workflow)
    return workflow
