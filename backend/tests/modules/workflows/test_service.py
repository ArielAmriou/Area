"""run_workflow(): the REAction nodes of a workflow, on the SQLite test database."""

from typing import Any

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.edge import Edge
from app.models.node import Node
from app.models.user import User
from app.models.workflow import Workflow
from app.modules.connectors import StopWorkflow
from app.modules.workflows import run_workflow
from app.modules.workflows import service as workflows_service


@pytest.fixture
def factory(db: Session) -> sessionmaker[Session]:
    return sessionmaker(bind=db.get_bind(), expire_on_commit=False)


def add_workflow(db: Session, *keys: str, enable: bool = True) -> int:
    """A workflow whose nodes form a chain in `keys` order, inserted in reverse."""
    user = User(email="workflow@example.com", hashed_password="x")
    db.add(user)
    db.flush()
    workflow = Workflow(user_id=user.id, name="test", enable=enable)
    db.add(workflow)
    db.flush()
    nodes = [
        Node(workflow_id=workflow.id, ref=f"n{i}", type=key, params={"content": key})
        for i, key in enumerate(keys)
    ]
    db.add_all(reversed(nodes))
    db.flush()
    db.add_all(
        Edge(
            workflow_id=workflow.id,
            source_node_id=nodes[i - 1].id if i else None,
            target_node_id=node.id,
        )
        for i, node in enumerate(nodes)
    )
    db.commit()
    return workflow.id


def test_nodes_run_in_order_with_the_previous_output(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, "first", "second")
    calls: list[tuple[str, dict[str, Any] | None]] = []

    async def reaction(
        key: str, params: dict[str, Any], user_id: int, previous: Any
    ) -> dict[str, Any]:
        calls.append((key, previous))
        return {"from": key}

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls == [("first", {"n": 1}), ("second", {"from": "first"})]


def test_failing_node_stops_the_chain(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, "fails", "never.reached")
    calls: list[str] = []

    async def reaction(key: str, *args: Any) -> dict[str, Any]:
        calls.append(key)
        raise RuntimeError("service down")

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls == ["fails"]


def test_deleted_workflow_runs_nothing(
    factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def reaction(*args: Any) -> dict[str, Any]:
        raise AssertionError("ran a node of a missing workflow")

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(999, {"n": 1}, factory)


def test_turned_off_workflow_runs_nothing(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, "never.reached", enable=False)
    calls: list[str] = []

    async def reaction(key: str, *args: Any) -> dict[str, Any]:
        calls.append(key)
        return {}

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls == []


def test_false_condition_stops_the_chain(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, "logic.if", "never.reached")
    calls: list[str] = []

    async def reaction(key: str, *args: Any) -> dict[str, Any]:
        calls.append(key)
        raise StopWorkflow

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls == ["logic.if"]
