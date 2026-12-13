from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.node import Node
from app.models.workflow import Workflow

from ...helpers import auth_header, login, register


def _user(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    user_id = register(client, email)["id"]
    return user_id, auth_header(login(client, email))


def _workflow(db: Session, user_id: int, name: str = "Old") -> int:
    workflow = Workflow(user_id=user_id, name=name)
    db.add(workflow)
    db.commit()
    return workflow.id


def _discord(content: str) -> dict[str, Any]:
    return {"type": "discord.post_message", "params": {"content": content}}


def _nodes(db: Session, workflow_id: int) -> list[tuple[int, str, dict[str, Any]]]:
    rows = db.scalars(
        select(Node).where(Node.workflow_id == workflow_id).order_by(Node.position)
    ).all()
    return [(n.position, n.type, n.params) for n in rows]


def test_replaces_name_switch_and_reactions(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    response = client.put(
        f"/workflows/{workflow_id}",
        json={
            "name": "  Morning ",
            "enable": False,
            "reactions": [_discord("first"), _discord("second")],
        },
        headers=headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == workflow_id
    assert body["name"] == "Morning"
    assert body["enable"] is False
    assert body["reactions"] == [_discord("first"), _discord("second")]
    assert _nodes(db, workflow_id) == [
        (0, "discord.post_message", {"content": "first"}),
        (1, "discord.post_message", {"content": "second"}),
    ]


def test_a_second_update_replaces_the_previous_reactions(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    url = f"/workflows/{workflow_id}"
    client.put(
        url,
        json={"name": "w", "reactions": [_discord("a"), _discord("b"), _discord("c")]},
        headers=headers,
    )

    client.put(url, json={"name": "w", "reactions": [_discord("z")]}, headers=headers)
    assert _nodes(db, workflow_id) == [(0, "discord.post_message", {"content": "z"})]

    response = client.put(url, json={"name": "w", "reactions": []}, headers=headers)
    assert response.json()["reactions"] == []
    assert _nodes(db, workflow_id) == []


def test_enable_is_kept_when_not_sent(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    url = f"/workflows/{workflow_id}"
    client.put(
        url, json={"name": "w", "enable": False, "reactions": []}, headers=headers
    )

    response = client.put(url, json={"name": "w", "reactions": []}, headers=headers)

    assert response.json()["enable"] is False


def test_updating_only_the_reactions_changes_updated_at(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id, name="same")
    before = db.get(Workflow, workflow_id).updated_at  # type: ignore[union-attr]

    response = client.put(
        f"/workflows/{workflow_id}",
        json={"name": "same", "reactions": [_discord("x")]},
        headers=headers,
    )

    assert response.json()["updated_at"] != before.isoformat()


def test_a_workflow_of_someone_else_is_not_found(
    client: TestClient, db: Session
) -> None:
    _, alice = _user(client, "alice@example.com")
    bob_id, _ = _user(client, "bob@example.com")
    bobs = _workflow(db, bob_id, name="Bob's")

    response = client.put(
        f"/workflows/{bobs}",
        json={"name": "stolen", "reactions": [_discord("x")]},
        headers=alice,
    )

    assert response.status_code == 404
    assert db.get(Workflow, bobs).name == "Bob's"  # type: ignore[union-attr]
    assert _nodes(db, bobs) == []


def test_an_unknown_workflow_is_not_found(client: TestClient) -> None:
    _, headers = _user(client, "alice@example.com")

    response = client.put(
        "/workflows/999", json={"name": "w", "reactions": []}, headers=headers
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("reactions", "bad_index"),
    [
        ([{"type": "nope.nothing", "params": {}}], 0),
        ([_discord("ok"), _discord("x" * 2001)], 1),
        ([{"type": "discord.post_message", "params": {"content": 5}}], 0),
    ],
)
def test_a_bad_reaction_is_refused_and_nothing_changes(
    client: TestClient,
    db: Session,
    reactions: list[dict[str, Any]],
    bad_index: int,
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    url = f"/workflows/{workflow_id}"
    client.put(
        url, json={"name": "kept", "reactions": [_discord("kept")]}, headers=headers
    )

    response = client.put(
        url, json={"name": "changed", "reactions": reactions}, headers=headers
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail[0]["loc"] == ["body", "reactions", bad_index]
    assert detail[0]["msg"]
    db.expire_all()
    assert db.get(Workflow, workflow_id).name == "kept"  # type: ignore[union-attr]
    assert _nodes(db, workflow_id) == [(0, "discord.post_message", {"content": "kept"})]


def test_placeholders_are_accepted(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    response = client.put(
        f"/workflows/{workflow_id}",
        json={"name": "w", "reactions": [_discord("Mail: {{previous.subject}}")]},
        headers=headers,
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {"reactions": []},
        {"name": "w"},
        {"name": "", "reactions": []},
        {"name": "x" * 51, "reactions": []},
        {"name": "w", "reactions": [_discord("x")] * 51},
        {"name": "w", "reactions": [{"type": "discord.post_message"}]},
    ],
)
def test_a_badly_shaped_body_is_refused(
    client: TestClient, db: Session, body: dict[str, Any]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    response = client.put(f"/workflows/{workflow_id}", json=body, headers=headers)

    assert response.status_code == 422


def test_needs_a_login(client: TestClient) -> None:
    response = client.put("/workflows/1", json={"name": "w", "reactions": []})

    assert response.status_code == 401
