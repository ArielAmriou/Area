from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, status
from sqlalchemy.orm import sessionmaker

from app.dependencies import CurrentUser, DbSession
from app.models.workflow import RunTrigger, Workflow, WorkflowArchive

from .repository import (
    create_workflow,
    get_run_steps,
    get_user_workflow,
    get_user_workflows,
    get_workflow_graph,
    get_workflow_run,
    get_workflow_runs,
)
from .schemas import (
    RunDetail,
    RunRead,
    StepRead,
    WorkflowCreate,
    WorkflowPatch,
    WorkflowRead,
)
from .service import manual_event, patch_workflow, run_workflow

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


@router.post(
    "/{workflow_id}/run",
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Workflow not found"},
        status.HTTP_409_CONFLICT: {"description": "The workflow has no REAction"},
    },
)
def run_my_workflow(
    workflow_id: int,
    current_user: CurrentUser,
    db: DbSession,
    background_tasks: BackgroundTasks,
) -> None:
    """Run the saved REActions of a workflow of the logged-in user once, now.

    This is the manual trigger: it does not wait for the action, does not
    change its next run, and works even when the workflow is turned off. The
    event is `{"trigger": "manual", "fired_at": <UTC ISO date>}`: the nodes
    hanging from the trigger get it as their previous node, and every node can
    read it with `{{trigger.name}}`. The run starts once the answer (`202`) is
    sent. A workflow of someone else is answered like one that does not exist
    (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    nodes, _ = get_workflow_graph(db, workflow.id)
    if not nodes:
        raise HTTPException(status.HTTP_409_CONFLICT, "The workflow has no REAction")
    # A new session on the same database as this request's, for the run.
    factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)
    background_tasks.add_task(
        run_workflow,
        workflow.id,
        manual_event(),
        factory,
        ignore_switch=True,
        trigger=RunTrigger.MANUAL,
    )


@router.get(
    "/{workflow_id}/runs",
    response_model=list[RunRead],
    responses={status.HTTP_404_NOT_FOUND: {"description": "Workflow not found"}},
)
def list_my_workflow_runs(
    workflow_id: int,
    current_user: CurrentUser,
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Sequence[WorkflowArchive]:
    """The run history of a workflow of the logged-in user, newest first.

    A run is listed as soon as it starts, as `running`: poll this route to see
    it end. A workflow of someone else is answered like one that does not exist
    (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    return get_workflow_runs(db, workflow.id, skip=skip, limit=limit)


@router.get(
    "/{workflow_id}/runs/{run_id}",
    response_model=RunDetail,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Run not found"}},
)
def read_my_workflow_run(
    workflow_id: int, run_id: int, current_user: CurrentUser, db: DbSession
) -> RunDetail:
    """One run of a workflow of the logged-in user, with the event and each step.

    The steps appear while the run goes: poll this route until `status` is no
    longer `running`. A run of another workflow, or a workflow of someone else,
    is answered like one that does not exist (`404`).
    """
    workflow = get_user_workflow(db, current_user.id, workflow_id)
    run = None if workflow is None else get_workflow_run(db, workflow.id, run_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Run not found")
    return RunDetail(
        **RunRead.model_validate(run).model_dump(),
        event=run.event,
        steps=[StepRead.model_validate(step) for step in get_run_steps(db, run.id)],
    )
