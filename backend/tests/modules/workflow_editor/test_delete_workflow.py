from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.hook import Hook
from app.models.node import Node
from app.models.workflow import Workflow, WorkflowArchive, WorkflowRunStep

from ...helpers import auth_header, chain, login, register

EVERY_5_MIN = {"type": "timer.every", "params": {"type": "minutes", "minutes": 5}}


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def _discord(content: str) -> dict[str, Any]:
    return {"type": "discord.post_message", "params": {"content": content}}


def _create(db: Session, user_id: int, name: str = "Morning") -> int:
    workflow = Workflow(user_id=user_id, name=name)
    db.add(workflow)
    db.commit()
    return workflow.id


def _save(client: TestClient, headers: dict[str, str], workflow_id: int) -> None:
    response = client.put(
        f"/workflows/{workflow_id}",
        json={
            "name": "Morning",
            "action": EVERY_5_MIN,
            **chain(_discord("first"), _discord("second")),
        },
        headers=headers,
    )
    assert response.status_code == 200


def test_deletes_the_workflow_with_its_content(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)
    _save(client, headers, workflow_id)
    run = WorkflowArchive(workflow_id=workflow_id)
    db.add(run)
    db.flush()
    db.add(WorkflowRunStep(run_id=run.id, node_ref="n0", type="discord.post_message"))
    db.commit()

    response = client.delete(f"/workflows/{workflow_id}", headers=headers)

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/workflows/{workflow_id}", headers=headers).status_code == 404
    assert client.get("/workflows/", headers=headers).json() == []
    for model in (Node, Edge, Hook, WorkflowArchive, WorkflowRunStep):
        assert db.scalars(select(model)).all() == []


def test_deletes_an_empty_workflow(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)

    response = client.delete(f"/workflows/{workflow_id}", headers=headers)

    assert response.status_code == 204


def test_keeps_the_other_workflows(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    first = _create(db, user_id, "First")
    second = _create(db, user_id, "Second")
    _save(client, headers, first)
    _save(client, headers, second)

    client.delete(f"/workflows/{first}", headers=headers)

    remaining = client.get("/workflows/", headers=headers).json()
    assert [w["id"] for w in remaining] == [second]
    assert len(db.scalars(select(Hook)).all()) == 1
    assert len(db.scalars(select(Node)).all()) == 2
    assert len(db.scalars(select(Edge)).all()) == 2


def test_another_users_workflow_is_404_and_kept(
    client: TestClient, db: Session
) -> None:
    owner_id, owner_headers = _user(client, "alice@example.com")
    _, other_headers = _user(client, "bob@example.com")
    workflow_id = _create(db, owner_id)
    _save(client, owner_headers, workflow_id)

    response = client.delete(f"/workflows/{workflow_id}", headers=other_headers)

    assert response.status_code == 404
    assert (
        client.get(f"/workflows/{workflow_id}", headers=owner_headers).status_code
        == 200
    )


def test_unknown_workflow_is_404(client: TestClient) -> None:
    _, headers = _user(client, "alice@example.com")

    assert client.delete("/workflows/999", headers=headers).status_code == 404


def test_deleting_twice_gives_404(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)

    assert (
        client.delete(f"/workflows/{workflow_id}", headers=headers).status_code == 204
    )
    assert (
        client.delete(f"/workflows/{workflow_id}", headers=headers).status_code == 404
    )


def test_requires_login(client: TestClient) -> None:
    assert client.delete("/workflows/1").status_code == 401
