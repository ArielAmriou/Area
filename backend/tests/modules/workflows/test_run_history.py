"""GET /workflows/{id}/runs and GET /workflows/{id}/runs/{run_id}: the run history."""

import datetime as dt

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.workflow import (
    RunTrigger,
    StepStatus,
    Workflow,
    WorkflowArchive,
    WorkflowRunStep,
    WorkflowStatus,
)

from ...helpers import auth_header, login, register

START = dt.datetime(2026, 12, 1, 8, 0, tzinfo=dt.UTC)


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def _workflow(db: Session, user_id: int) -> int:
    workflow = Workflow(user_id=user_id, name="Morning")
    db.add(workflow)
    db.commit()
    return workflow.id


def _run(
    db: Session,
    workflow_id: int,
    minutes: int = 0,
    status: WorkflowStatus = WorkflowStatus.SUCCESS,
) -> int:
    """A run of the workflow started `minutes` after START."""
    start = START + dt.timedelta(minutes=minutes)
    run = WorkflowArchive(
        workflow_id=workflow_id,
        status=status,
        trigger=RunTrigger.HOOK,
        event={"n": minutes},
        start_at=start,
        end_at=None if status == WorkflowStatus.RUNNING else start,
    )
    db.add(run)
    db.commit()
    return run.id


def test_lists_the_runs_newest_first(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    old = _run(db, workflow_id, minutes=0)
    new = _run(db, workflow_id, minutes=5, status=WorkflowStatus.RUNNING)

    response = client.get(f"/workflows/{workflow_id}/runs", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert [run["id"] for run in body] == [new, old]
    assert body[0] == {
        "id": new,
        "workflow_id": workflow_id,
        "status": "running",
        "trigger": "hook",
        "start_at": body[0]["start_at"],
        "end_at": None,
    }
    assert dt.datetime.fromisoformat(body[0]["start_at"]).replace(
        tzinfo=dt.UTC
    ) == START + dt.timedelta(minutes=5)


def test_pages_the_runs(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    ids = [_run(db, workflow_id, minutes=m) for m in range(3)]

    response = client.get(
        f"/workflows/{workflow_id}/runs?skip=1&limit=1", headers=headers
    )

    assert [run["id"] for run in response.json()] == [ids[1]]


def test_lists_only_the_runs_of_this_workflow(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    first = _workflow(db, user_id)
    second = _workflow(db, user_id)
    _run(db, second)

    response = client.get(f"/workflows/{first}/runs", headers=headers)

    assert response.json() == []


def test_reads_a_run_with_its_steps(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    run_id = _run(db, workflow_id, status=WorkflowStatus.FAILED)
    db.add_all(
        [
            WorkflowRunStep(
                run_id=run_id,
                node_ref="ok",
                type="discord.post_message",
                status=StepStatus.SUCCESS,
                branch="out",
                output={"id": "1"},
                start_at=START,
                end_at=START,
            ),
            WorkflowRunStep(
                run_id=run_id,
                node_ref="bad",
                type="telegram.send_message",
                status=StepStatus.FAILED,
                error="RuntimeError: down",
                start_at=START,
                end_at=START,
            ),
            WorkflowRunStep(
                run_id=run_id,
                node_ref="below",
                type="discord.post_message",
                status=StepStatus.SKIPPED,
            ),
        ]
    )
    db.commit()

    response = client.get(f"/workflows/{workflow_id}/runs/{run_id}", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == run_id
    assert body["status"] == "failed"
    assert body["event"] == {"n": 0}
    steps = body["steps"]
    assert [step["node_ref"] for step in steps] == ["ok", "bad", "below"]
    assert steps[0]["status"] == "success"
    assert steps[0]["branch"] == "out"
    assert steps[0]["output"] == {"id": "1"}
    assert steps[1]["status"] == "failed"
    assert steps[1]["error"] == "RuntimeError: down"
    assert steps[2] == {
        "id": steps[2]["id"],
        "node_ref": "below",
        "type": "discord.post_message",
        "status": "skipped",
        "branch": None,
        "output": None,
        "error": None,
        "start_at": None,
        "end_at": None,
    }


def test_a_run_of_another_workflow_is_404(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    first = _workflow(db, user_id)
    second = _workflow(db, user_id)
    run_id = _run(db, second)

    response = client.get(f"/workflows/{first}/runs/{run_id}", headers=headers)

    assert response.status_code == 404


def test_the_history_of_someone_else_is_404(client: TestClient, db: Session) -> None:
    alice_id, _ = _user(client, "alice@example.com")
    _, bob_headers = _user(client, "bob@example.com")
    workflow_id = _workflow(db, alice_id)
    run_id = _run(db, workflow_id)

    runs = client.get(f"/workflows/{workflow_id}/runs", headers=bob_headers)
    run = client.get(f"/workflows/{workflow_id}/runs/{run_id}", headers=bob_headers)

    assert runs.status_code == 404
    assert run.status_code == 404


def test_unknown_workflow_or_run_is_404(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    assert client.get("/workflows/999/runs", headers=headers).status_code == 404
    assert (
        client.get(f"/workflows/{workflow_id}/runs/999", headers=headers).status_code
        == 404
    )


def test_needs_a_logged_in_user(client: TestClient) -> None:
    assert client.get("/workflows/1/runs").status_code == 401
    assert client.get("/workflows/1/runs/1").status_code == 401
