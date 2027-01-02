"""POST /workflows/{id}/run: the manual trigger of a workflow."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.node import Node
from app.models.workflow import RunTrigger, Workflow, WorkflowArchive
from app.modules.connectors import NodeResult
from app.modules.workflows import service as workflows_service

from ...helpers import auth_header, login, register


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def _create(db: Session, user_id: int, *keys: str, enable: bool = True) -> int:
    """A workflow whose nodes (ref = type = key) form a chain from the trigger."""
    workflow = Workflow(user_id=user_id, name="Morning", enable=enable)
    db.add(workflow)
    db.flush()
    nodes = [
        Node(workflow_id=workflow.id, ref=key, type=key, params={}) for key in keys
    ]
    db.add_all(nodes)
    db.flush()
    sources: list[int | None] = [None, *(node.id for node in nodes)]
    db.add_all(
        Edge(workflow_id=workflow.id, source_node_id=source, target_node_id=node.id)
        for source, node in zip(sources, nodes, strict=False)
    )
    db.commit()
    return workflow.id


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Any]]:
    """The REActions run, with their previous node, instead of really running them."""
    ran: list[tuple[str, Any]] = []

    async def reaction(
        key: str, params: dict[str, Any], user_id: int, previous: Any, **_: Any
    ) -> NodeResult:
        ran.append((key, previous))
        return NodeResult({"from": key})

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)
    return ran


def test_runs_the_reactions_with_a_manual_event(
    client: TestClient, db: Session, calls: list[tuple[str, Any]]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id, "first", "second")

    response = client.post(f"/workflows/{workflow_id}/run", headers=headers)

    assert response.status_code == 202
    assert [key for key, _ in calls] == ["first", "second"]
    first_previous = calls[0][1]
    assert first_previous["trigger"] == "manual"
    assert "fired_at" in first_previous
    assert calls[1][1] == {"from": "first"}


def test_the_run_is_recorded_as_manual(
    client: TestClient, db: Session, calls: list[tuple[str, Any]]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id, "first")

    client.post(f"/workflows/{workflow_id}/run", headers=headers)

    [run] = db.scalars(select(WorkflowArchive)).all()
    assert run.trigger == RunTrigger.MANUAL
    assert run.event["trigger"] == "manual"


def test_runs_a_workflow_that_is_turned_off(
    client: TestClient, db: Session, calls: list[tuple[str, Any]]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id, "first", enable=False)

    response = client.post(f"/workflows/{workflow_id}/run", headers=headers)

    assert response.status_code == 202
    assert [key for key, _ in calls] == ["first"]


def test_workflow_without_reaction_is_refused(
    client: TestClient, db: Session, calls: list[tuple[str, Any]]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)

    response = client.post(f"/workflows/{workflow_id}/run", headers=headers)

    assert response.status_code == 409
    assert calls == []


def test_workflow_of_someone_else_is_not_found(
    client: TestClient, db: Session, calls: list[tuple[str, Any]]
) -> None:
    alice_id, _ = _user(client, "alice@example.com")
    _, bob_headers = _user(client, "bob@example.com")
    workflow_id = _create(db, alice_id, "first")

    response = client.post(f"/workflows/{workflow_id}/run", headers=bob_headers)

    assert response.status_code == 404
    assert calls == []


def test_needs_a_logged_in_user(client: TestClient, db: Session) -> None:
    response = client.post("/workflows/1/run")

    assert response.status_code == 401
