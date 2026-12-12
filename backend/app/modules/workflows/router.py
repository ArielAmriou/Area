from fastapi import APIRouter, status

from app.dependencies import CurrentUser, DbSession
from app.models.workflow import Workflow

from .repository import create_workflow
from .schemas import WorkflowCreate, WorkflowRead

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post("/", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
def create_my_workflow(
    body: WorkflowCreate, current_user: CurrentUser, db: DbSession
) -> Workflow:
    """Create an empty workflow for the logged-in user.

    The owner comes from the token, never from the body. The action and the
    REActions are added later, when the workflow is updated.
    """
    workflow = create_workflow(db, current_user.id, body.name)
    db.commit()
    db.refresh(workflow)
    return workflow
