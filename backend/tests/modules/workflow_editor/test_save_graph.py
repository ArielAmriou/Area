"""PUT /workflows/{id} with a tree of nodes: branches, fan-out and the graph rules."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.edge import Edge
from app.models.node import Node
from app.models.workflow import Workflow

from ...helpers import auth_header, chain, graph, login, register

CONDITION = {
    "type": "logic.if",
    "params": {"left": "a", "operator": "equals", "right": "a"},
}


def _discord(content: str) -> dict[str, Any]:
    return {"type": "discord.post_message", "params": {"content": content}}


def _node(ref: str, reaction: dict[str, Any]) -> dict[str, Any]:
    return {"id": ref, **reaction}


def _edge(source: str, target: str, branch: str = "out") -> dict[str, Any]:
    return {"source": source, "target": target, "branch": branch}


def _setup(client: TestClient, db: Session) -> tuple[str, dict[str, str]]:
    user_id = register(client, "alice@example.com")["id"]
    workflow = Workflow(user_id=user_id, name="w")
    db.add(workflow)
    db.commit()
    return f"/workflows/{workflow.id}", auth_header(login(client, "alice@example.com"))


def _saved_edges(db: Session) -> list[tuple[str | None, str, str]]:
    db.expire_all()
    refs = {n.id: n.ref for n in db.scalars(select(Node))}
    return [
        (
            None if e.source_node_id is None else refs[e.source_node_id],
            refs[e.target_node_id],
            e.branch,
        )
        for e in db.scalars(select(Edge).order_by(Edge.id))
    ]


def test_saves_and_returns_a_tree_with_a_condition(
    client: TestClient, db: Session
) -> None:
    url, headers = _setup(client, db)
    body = {
        "nodes": [
            _node("check", CONDITION),
            _node("yes", _discord("yes")),
            _node("also", _discord("also")),
        ],
        "edges": [
            _edge("trigger", "check"),
            _edge("check", "yes", "true"),
            _edge("check", "also", "true"),
        ],
    }

    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.status_code == 200, response.text
    assert graph(response.json()) == body
    assert graph(client.get(url, headers=headers).json()) == body
    assert _saved_edges(db) == [
        (None, "check", "out"),
        ("check", "yes", "true"),
        ("check", "also", "true"),
    ]


def test_saves_a_condition_with_an_else(client: TestClient, db: Session) -> None:
    url, headers = _setup(client, db)
    body = {
        "nodes": [
            _node("check", CONDITION),
            _node("yes", _discord("yes")),
            _node("no", _discord("no")),
        ],
        "edges": [
            _edge("trigger", "check"),
            _edge("check", "yes", "true"),
            _edge("check", "no", "false"),
        ],
    }

    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.status_code == 200, response.text
    assert graph(response.json()) == body
    assert _saved_edges(db) == [
        (None, "check", "out"),
        ("check", "yes", "true"),
        ("check", "no", "false"),
    ]


def test_saves_a_condition_with_else_ifs(client: TestClient, db: Session) -> None:
    url, headers = _setup(client, db)
    condition = {**CONDITION["params"], "else_ifs": [CONDITION["params"]] * 2}
    body = {
        "nodes": [
            _node("check", {"type": "logic.if", "params": condition}),
            _node("first", _discord("first")),
            _node("second", _discord("second")),
            _node("none", _discord("none")),
        ],
        "edges": [
            _edge("trigger", "check"),
            _edge("check", "first", "else_if_1"),
            _edge("check", "second", "else_if_2"),
            _edge("check", "none", "false"),
        ],
    }

    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.status_code == 200, response.text
    assert graph(response.json()) == body


def test_several_nodes_can_hang_from_the_same_branch(
    client: TestClient, db: Session
) -> None:
    url, headers = _setup(client, db)
    body = {
        "nodes": [_node("a", _discord("a")), _node("b", _discord("b"))],
        "edges": [_edge("trigger", "a"), _edge("trigger", "b")],
    }

    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.status_code == 200, response.text
    assert graph(response.json()) == body


def test_the_branch_defaults_to_out(client: TestClient, db: Session) -> None:
    url, headers = _setup(client, db)

    response = client.put(
        url,
        json={
            "name": "w",
            "nodes": [_node("a", _discord("a"))],
            "edges": [{"source": "trigger", "target": "a"}],
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["edges"] == [_edge("trigger", "a")]


def test_refs_are_kept_across_saves(client: TestClient, db: Session) -> None:
    url, headers = _setup(client, db)
    body = {
        "nodes": [_node("8f1c-uuid_like", _discord("a"))],
        "edges": [_edge("trigger", "8f1c-uuid_like")],
    }

    client.put(url, json={"name": "w", **body}, headers=headers)
    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.json()["nodes"][0]["id"] == "8f1c-uuid_like"


A = _node("a", _discord("a"))
B = _node("b", _discord("b"))
IF = _node("if", CONDITION)
ELSE_IF = {
    "type": "logic.if",
    "params": {**CONDITION["params"], "else_ifs": [CONDITION["params"]]},
}


@pytest.mark.parametrize(
    ("nodes", "edges", "loc", "message"),
    [
        ([A, A], [_edge("trigger", "a")], ["nodes", 1], "duplicate id"),
        (
            [_node("trigger", _discord("x"))],
            [_edge("trigger", "trigger")],
            ["nodes", 0],
            "reserved",
        ),
        ([A], [_edge("trigger", "a"), _edge("x", "a")], ["edges", 1], "unknown source"),
        ([A], [_edge("trigger", "x")], ["edges", 0], "unknown target"),
        ([A], [_edge("trigger", "a"), _edge("a", "a")], ["edges", 1], "itself"),
        ([A], [_edge("trigger", "a", "true")], ["edges", 0], "unknown branch"),
        (
            [IF, A],
            [_edge("trigger", "if"), _edge("if", "a")],
            ["edges", 1],
            "unknown branch",
        ),
        (
            [IF, A],
            [_edge("trigger", "if"), _edge("if", "a", "else")],
            ["edges", 1],
            "unknown branch",
        ),
        (
            [IF, A],
            [_edge("trigger", "if"), _edge("if", "a", "else_if_1")],
            ["edges", 1],
            "unknown branch",
        ),
        (
            [_node("if", ELSE_IF), A],
            [_edge("trigger", "if"), _edge("if", "a", "else_if_2")],
            ["edges", 1],
            "unknown branch",
        ),
        (
            [A, B],
            [_edge("trigger", "a"), _edge("trigger", "b"), _edge("a", "b")],
            ["edges", 2],
            "already has a parent",
        ),
        ([A, B], [_edge("trigger", "a")], ["nodes", 1], "not linked"),
        (
            [A, B, IF],
            [_edge("trigger", "if"), _edge("a", "b"), _edge("b", "a")],
            ["nodes", 0],
            "loop",
        ),
    ],
)
def test_a_wrong_graph_is_refused_and_nothing_changes(
    client: TestClient,
    db: Session,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    loc: list[str | int],
    message: str,
) -> None:
    url, headers = _setup(client, db)
    kept = chain(_discord("kept"))
    client.put(url, json={"name": "w", **kept}, headers=headers)

    response = client.put(
        url, json={"name": "w", "nodes": nodes, "edges": edges}, headers=headers
    )

    assert response.status_code == 422
    [detail] = response.json()["detail"]
    assert detail["loc"] == ["body", *loc]
    assert message in detail["msg"]
    assert graph(client.get(url, headers=headers).json()) == kept


@pytest.mark.parametrize("ref", ["", "has space", "a.b", "x" * 65, "{{x}}"])
def test_a_badly_shaped_ref_is_refused(
    client: TestClient, db: Session, ref: str
) -> None:
    url, headers = _setup(client, db)

    response = client.put(
        url,
        json={
            "name": "w",
            "nodes": [_node(ref, _discord("a"))],
            "edges": [_edge("trigger", ref)],
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_a_placeholder_can_name_a_node_above(client: TestClient, db: Session) -> None:
    url, headers = _setup(client, db)
    body = {
        "nodes": [
            _node("first", _discord("x")),
            _node("check", CONDITION),
            _node("last", _discord("{{nodes.first.id}} at {{trigger.minute}}")),
        ],
        "edges": [
            _edge("trigger", "first"),
            _edge("first", "check"),
            _edge("check", "last", "true"),
        ],
    }

    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    ("content", "why"),
    [
        ("{{nodes.sibling.x}}", "a sibling"),
        ("{{nodes.below.x}}", "a node below"),
        ("{{nodes.self.x}}", "itself"),
        ("{{nodes.ghost.x}}", "an unknown node"),
    ],
)
def test_a_placeholder_naming_a_node_not_above_is_refused(
    client: TestClient, db: Session, content: str, why: str
) -> None:
    url, headers = _setup(client, db)
    body = {
        "nodes": [
            _node("sibling", _discord("x")),
            _node("self", _discord(content)),
            _node("below", _discord("y")),
        ],
        "edges": [
            _edge("trigger", "sibling"),
            _edge("trigger", "self"),
            _edge("self", "below"),
        ],
    }

    response = client.put(url, json={"name": "w", **body}, headers=headers)

    assert response.status_code == 422, why
    [detail] = response.json()["detail"]
    assert detail["loc"] == ["body", "nodes", 1]
    assert "is not a step before this one" in detail["msg"]
