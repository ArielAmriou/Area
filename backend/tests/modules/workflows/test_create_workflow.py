import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workflow import Workflow

from ...helpers import auth_header, login, register


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def test_creates_a_workflow_owned_by_the_logged_in_user(
    client: TestClient, db: Session
) -> None:
    alice_id, alice = _user(client, "alice@example.com")

    response = client.post("/workflows/", json={"name": "Morning"}, headers=alice)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Morning"
    assert body["enable"] is True
    assert set(body) == {"id", "name", "enable", "created_at", "updated_at"}
    saved = db.scalars(select(Workflow)).all()
    assert [(w.id, w.user_id, w.name) for w in saved] == [
        (body["id"], alice_id, "Morning")
    ]


def test_the_owner_cannot_be_chosen_in_the_body(
    client: TestClient, db: Session
) -> None:
    alice_id, alice = _user(client, "alice@example.com")
    bob_id, _ = _user(client, "bob@example.com")

    response = client.post(
        "/workflows/", json={"name": "Mine", "user_id": bob_id}, headers=alice
    )

    assert response.status_code == 201
    assert db.scalars(select(Workflow.user_id)).all() == [alice_id]


def test_the_name_is_trimmed(client: TestClient) -> None:
    _, alice = _user(client, "alice@example.com")

    response = client.post("/workflows/", json={"name": "  Morning  "}, headers=alice)

    assert response.json()["name"] == "Morning"


@pytest.mark.parametrize("name", ["", "   ", "x" * 51])
def test_a_bad_name_is_refused(client: TestClient, name: str) -> None:
    _, alice = _user(client, "alice@example.com")

    response = client.post("/workflows/", json={"name": name}, headers=alice)

    assert response.status_code == 422


def test_a_missing_name_is_refused(client: TestClient) -> None:
    _, alice = _user(client, "alice@example.com")

    assert client.post("/workflows/", json={}, headers=alice).status_code == 422


def test_needs_a_login(client: TestClient) -> None:
    assert client.post("/workflows/", json={"name": "x"}).status_code == 401
