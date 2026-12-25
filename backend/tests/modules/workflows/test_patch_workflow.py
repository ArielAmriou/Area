"""PATCH /workflows/{id}: rename or turn on/off, keeping the action and the graph."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.workflow import Workflow

from ...helpers import auth_header, chain, graph, login, register

EVERY_5_MIN = {"type": "timer.every", "params": {"type": "minutes", "minutes": 5}}
DISCORD = {"type": "discord.post_message", "params": {"content": "hi"}}


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def _saved_workflow(client: TestClient, db: Session, user_id: int, headers: Any) -> int:
    workflow = Workflow(user_id=user_id, name="Old")
    db.add(workflow)
    db.commit()
    response = client.put(
        f"/workflows/{workflow.id}",
        json={"name": "Old", "action": EVERY_5_MIN, **chain(DISCORD)},
        headers=headers,
    )
    assert response.status_code == 200
    return workflow.id


def test_turns_off_and_keeps_the_rest(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _saved_workflow(client, db, user_id, headers)

    response = client.patch(
        f"/workflows/{workflow_id}", json={"enable": False}, headers=headers
    )

    assert response.status_code == 200
    assert response.json()["enable"] is False
    assert response.json()["name"] == "Old"
    full = client.get(f"/workflows/{workflow_id}", headers=headers).json()
    assert full["action"] == EVERY_5_MIN
    assert graph(full) == chain(DISCORD)


def test_renames(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _saved_workflow(client, db, user_id, headers)

    response = client.patch(
        f"/workflows/{workflow_id}", json={"name": "  New "}, headers=headers
    )

    assert response.json()["name"] == "New"
    assert response.json()["enable"] is True


def test_an_empty_body_changes_nothing(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _saved_workflow(client, db, user_id, headers)

    response = client.patch(f"/workflows/{workflow_id}", json={}, headers=headers)

    assert response.status_code == 200
    assert (response.json()["name"], response.json()["enable"]) == ("Old", True)


@pytest.mark.parametrize(
    "body", [{"name": ""}, {"name": "x" * 51}, {"enable": "maybe"}]
)
def test_a_bad_body_is_refused(
    client: TestClient, db: Session, body: dict[str, Any]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _saved_workflow(client, db, user_id, headers)

    response = client.patch(f"/workflows/{workflow_id}", json=body, headers=headers)

    assert response.status_code == 422


def test_a_workflow_of_someone_else_is_not_found(
    client: TestClient, db: Session
) -> None:
    bob_id, bob = _user(client, "bob@example.com")
    _, alice = _user(client, "alice@example.com")
    bobs = _saved_workflow(client, db, bob_id, bob)

    response = client.patch(f"/workflows/{bobs}", json={"enable": False}, headers=alice)

    assert response.status_code == 404
    db.expire_all()
    assert db.get(Workflow, bobs).enable is True  # type: ignore[union-attr]


def test_needs_a_login(client: TestClient) -> None:
    assert client.patch("/workflows/1", json={"enable": False}).status_code == 401
