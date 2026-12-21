from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.hook import Hook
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


def _nodes(db: Session, workflow_id: int) -> list[tuple[str, str, dict[str, Any]]]:
    rows = db.scalars(
        select(Node).where(Node.workflow_id == workflow_id).order_by(Node.id)
    ).all()
    return [(n.ref, n.type, n.params) for n in rows]


def _edges(db: Session, workflow_id: int) -> list[tuple[str | None, str, str]]:
    """(source ref or None for the trigger, target ref, branch) of each edge."""
    refs = {n.id: n.ref for n in db.scalars(select(Node)).all()}
    rows = db.scalars(
        select(Edge).where(Edge.workflow_id == workflow_id).order_by(Edge.id)
    ).all()
    return [
        (
            refs.get(e.source_node_id) if e.source_node_id else None,
            refs[e.target_node_id],
            e.branch,
        )
        for e in rows
    ]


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
        ("n0", "discord.post_message", {"content": "first"}),
        ("n1", "discord.post_message", {"content": "second"}),
    ]
    assert _edges(db, workflow_id) == [(None, "n0", "out"), ("n0", "n1", "out")]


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
    assert _nodes(db, workflow_id) == [("n0", "discord.post_message", {"content": "z"})]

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
    assert _nodes(db, workflow_id) == [
        ("n0", "discord.post_message", {"content": "kept"})
    ]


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


# --- the action (hook) of the workflow ---

EVERY_5_MIN = {"type": "timer.every", "params": {"type": "minutes", "minutes": 5}}
EVERY_DAY = {
    "type": "timer.every",
    "params": {"type": "day", "time": "08:00", "timezone": "Europe/Paris"},
}


def _hooks(db: Session, workflow_id: int) -> list[Hook]:
    db.expire_all()
    return list(db.scalars(select(Hook).where(Hook.workflow_id == workflow_id)))


def _save(
    client: TestClient, headers: dict[str, str], workflow_id: int, **fields: Any
) -> Any:
    body = {"name": "w", "reactions": []} | fields
    return client.put(f"/workflows/{workflow_id}", json=body, headers=headers)


def test_sets_the_action_and_schedules_its_first_run(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    response = _save(client, headers, workflow_id, action=EVERY_5_MIN)

    assert response.status_code == 200
    assert response.json()["action"] == EVERY_5_MIN
    [hook] = _hooks(db, workflow_id)
    assert (hook.type, hook.params, hook.enable) == (
        "timer.every",
        EVERY_5_MIN["params"],
        True,
    )
    assert hook.next_run_at is not None


def test_a_workflow_without_action_says_null(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    response = _save(client, headers, workflow_id)

    assert response.json()["action"] is None
    assert _hooks(db, workflow_id) == []


def test_a_new_action_replaces_the_old_one(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    _save(client, headers, workflow_id, action=EVERY_5_MIN)

    response = _save(client, headers, workflow_id, action=EVERY_DAY)

    assert response.json()["action"] == EVERY_DAY
    [hook] = _hooks(db, workflow_id)
    assert hook.params == EVERY_DAY["params"]


def test_saving_the_same_action_keeps_the_hook_untouched(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    _save(client, headers, workflow_id, action=EVERY_5_MIN)
    [hook] = _hooks(db, workflow_id)
    hook.state = {"last_seen": 42}
    db.commit()
    hook_id = hook.id

    _save(client, headers, workflow_id, name="renamed", action=EVERY_5_MIN)

    [same] = _hooks(db, workflow_id)
    assert (same.id, same.state) == (hook_id, {"last_seen": 42})


def test_a_missing_action_keeps_the_current_one(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    _save(client, headers, workflow_id, action=EVERY_5_MIN)

    response = _save(client, headers, workflow_id, name="renamed")

    assert response.json()["action"] == EVERY_5_MIN
    assert len(_hooks(db, workflow_id)) == 1


def test_a_null_action_removes_it(client: TestClient, db: Session) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    _save(client, headers, workflow_id, action=EVERY_5_MIN)

    response = _save(client, headers, workflow_id, action=None)

    assert response.json()["action"] is None
    assert _hooks(db, workflow_id) == []


def test_saving_again_a_one_off_action_that_already_ran_is_accepted(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    in_ten = {"type": "timer.once", "params": {"type": "in", "minutes": 10}}
    _save(client, headers, workflow_id, action=in_ten)
    [hook] = _hooks(db, workflow_id)
    hook.next_run_at = None  # it ran: nothing left
    db.commit()

    response = _save(client, headers, workflow_id, name="renamed", action=in_ten)

    assert response.status_code == 200
    assert _hooks(db, workflow_id)[0].next_run_at is None


@pytest.mark.parametrize(
    "action",
    [
        {"type": "nope.nothing", "params": {}},
        {"type": "timer.every", "params": {"type": "minutes", "minutes": 0}},
        {"type": "timer.every", "params": {}},
        {
            "type": "timer.once",
            "params": {"type": "at", "at": "2000-01-01T00:00:00+00:00"},
        },
    ],
)
def test_a_bad_action_is_refused_and_nothing_changes(
    client: TestClient, db: Session, action: dict[str, Any]
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)
    _save(
        client,
        headers,
        workflow_id,
        name="kept",
        action=EVERY_5_MIN,
        reactions=[_discord("kept")],
    )

    response = _save(
        client,
        headers,
        workflow_id,
        name="changed",
        action=action,
        reactions=[_discord("changed")],
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail[0]["loc"] == ["body", "action"]
    assert detail[0]["msg"]
    db.expire_all()
    assert db.get(Workflow, workflow_id).name == "kept"  # type: ignore[union-attr]
    assert _nodes(db, workflow_id) == [
        ("n0", "discord.post_message", {"content": "kept"})
    ]
    [hook] = _hooks(db, workflow_id)
    assert hook.params == EVERY_5_MIN["params"]


def test_a_bad_reaction_cancels_the_new_action_too(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "alice@example.com")
    workflow_id = _workflow(db, user_id)

    response = _save(
        client,
        headers,
        workflow_id,
        action=EVERY_5_MIN,
        reactions=[{"type": "nope.nothing", "params": {}}],
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "reactions", 0]
    assert _hooks(db, workflow_id) == []


def test_the_action_of_someone_else_s_workflow_is_not_touched(
    client: TestClient, db: Session
) -> None:
    _, alice = _user(client, "alice@example.com")
    bob_id, bob = _user(client, "bob@example.com")
    bobs = _workflow(db, bob_id)
    _save(client, bob, bobs, action=EVERY_5_MIN)

    response = _save(client, alice, bobs, action=None)

    assert response.status_code == 404
    assert len(_hooks(db, bobs)) == 1


def test_a_condition_links_the_next_reaction_from_its_true_branch(
    client: TestClient, db: Session
) -> None:
    user_id, headers = _user(client, "condition@example.com")
    workflow_id = _workflow(db, user_id)
    condition = {
        "type": "logic.if",
        "params": {"left": "a", "operator": "equals", "right": "a"},
    }

    response = client.put(
        f"/workflows/{workflow_id}",
        json={"name": "If", "reactions": [condition, _discord("then")]},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["reactions"] == [condition, _discord("then")]
    assert _edges(db, workflow_id) == [(None, "n0", "out"), ("n0", "n1", "true")]
