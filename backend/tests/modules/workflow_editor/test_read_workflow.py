from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.workflow import Workflow

from ...helpers import auth_header, chain, graph, login, register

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


def test_returns_the_whole_workflow(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)
    client.put(
        f"/workflows/{workflow_id}",
        json={
            "name": "Morning",
            "action": EVERY_5_MIN,
            **chain(_discord("first"), _discord("second")),
        },
        headers=headers,
    )

    response = client.get(f"/workflows/{workflow_id}", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "id",
        "name",
        "enable",
        "created_at",
        "updated_at",
        "action",
        "nodes",
        "edges",
    }
    assert body["id"] == workflow_id
    assert body["name"] == "Morning"
    assert body["action"] == EVERY_5_MIN
    assert graph(body) == chain(_discord("first"), _discord("second"))


def test_reads_the_same_thing_that_put_returned(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)
    saved = client.put(
        f"/workflows/{workflow_id}",
        json={"name": "w", "action": EVERY_5_MIN, **chain(_discord("x"))},
        headers=headers,
    ).json()

    assert client.get(f"/workflows/{workflow_id}", headers=headers).json() == saved


def test_a_new_workflow_has_no_action_and_no_node(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _create(db, user_id)

    body = client.get(f"/workflows/{workflow_id}", headers=headers).json()

    assert body["action"] is None
    assert graph(body) == {"nodes": [], "edges": []}


def test_a_workflow_of_someone_else_is_not_found(
    client: TestClient, db: Session
) -> None:
    _, alice = _user(client, "alice@example.com")
    bob_id, _ = _user(client, "bob@example.com")
    bobs = _create(db, bob_id)

    assert client.get(f"/workflows/{bobs}", headers=alice).status_code == 404


def test_an_unknown_workflow_is_not_found(client: TestClient) -> None:
    _, headers = _user(client, "alice@example.com")

    assert client.get("/workflows/999", headers=headers).status_code == 404


def test_needs_a_login(client: TestClient) -> None:
    assert client.get("/workflows/1").status_code == 401
