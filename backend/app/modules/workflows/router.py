from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.dependencies import CurrentUser, DbSession
from app.models.workflow import Workflow

from .repository import create_workflow, get_user_workflows
from .schemas import WorkflowCreate, WorkflowRead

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
