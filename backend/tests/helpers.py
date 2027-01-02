from typing import Any

from fastapi.testclient import TestClient

PASSWORD = "correct-horse"


def register(client: TestClient, email: str, password: str = PASSWORD) -> dict:
    response = client.post(
        "/auth/register", json={"email": email, "password": password}
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str, password: str = PASSWORD) -> str:
    response = client.post(
        "/auth/login", data={"username": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def chain(*reactions: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """The `nodes` and `edges` of a straight chain: trigger -> n0 -> n1 -> ...

    Each REAction is `{"type": ..., "params": ...}`. Every edge leaves from the
    `out` branch, so put no `logic.if` in the middle of the chain.
    """
    nodes = [{"id": f"n{i}", **reaction} for i, reaction in enumerate(reactions)]
    edges = [
        {"source": f"n{i - 1}" if i else "trigger", "target": f"n{i}", "branch": "out"}
        for i in range(len(reactions))
    ]
    return {"nodes": nodes, "edges": edges}


def graph(body: dict[str, Any]) -> dict[str, Any]:
    """The `nodes` and `edges` of a workflow answered by the server."""
    return {"nodes": body["nodes"], "edges": body["edges"]}
