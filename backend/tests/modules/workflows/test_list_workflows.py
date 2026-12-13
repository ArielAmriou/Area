from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.workflow import Workflow

from ...helpers import auth_header, login, register


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def test_lists_only_my_workflows_ordered_by_id(client: TestClient, db: Session) -> None:
    alice_id, alice = _user(client, "alice@example.com")
    bob_id, _ = _user(client, "bob@example.com")
    db.add_all(
        [
            Workflow(user_id=alice_id, name="first"),
            Workflow(user_id=bob_id, name="not mine"),
            Workflow(user_id=alice_id, name="second", enable=False),
        ]
    )
    db.commit()

    response = client.get("/workflows/", headers=alice)

    assert response.status_code == 200
    items = response.json()
    assert [item["name"] for item in items] == ["first", "second"]
    assert [item["enable"] for item in items] == [True, False]
    assert set(items[0]) == {"id", "name", "enable", "created_at", "updated_at"}


def test_a_user_without_workflows_gets_an_empty_list(client: TestClient) -> None:
    _, alice = _user(client, "alice@example.com")

    response = client.get("/workflows/", headers=alice)

    assert response.status_code == 200
    assert response.json() == []


def test_skip_and_limit(client: TestClient, db: Session) -> None:
    alice_id, alice = _user(client, "alice@example.com")
    db.add_all([Workflow(user_id=alice_id, name=f"w{i}") for i in range(3)])
    db.commit()

    response = client.get("/workflows/?skip=1&limit=1", headers=alice)

    assert [item["name"] for item in response.json()] == ["w1"]


def test_needs_a_login(client: TestClient) -> None:
    assert client.get("/workflows/").status_code == 401
