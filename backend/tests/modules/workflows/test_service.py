"""run_workflow(): the tree of REAction nodes of a workflow, on the SQLite test database."""

import asyncio
from typing import Any

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.edge import Edge
from app.models.node import Node
from app.models.user import User
from app.models.workflow import Workflow
from app.modules.connectors import NodeResult
from app.modules.workflows import run_workflow
from app.modules.workflows import service as workflows_service

Calls = list[tuple[str, dict[str, Any] | None]]


@pytest.fixture
def factory(db: Session) -> sessionmaker[Session]:
    return sessionmaker(bind=db.get_bind(), expire_on_commit=False)


def add_workflow(
    db: Session,
    nodes: list[str],
    edges: list[tuple[str | None, str, str]],
    enable: bool = True,
) -> int:
    """A workflow whose node refs are also their types, linked by `edges`.

    An edge is (source ref or None for the trigger, target ref, branch). The
    nodes are inserted in reverse, so their ids are not in tree order.
    """
    user = User(email="workflow@example.com", hashed_password="x")
    db.add(user)
    db.flush()
    workflow = Workflow(user_id=user.id, name="test", enable=enable)
    db.add(workflow)
    db.flush()
    by_ref = {
        ref: Node(workflow_id=workflow.id, ref=ref, type=ref, params={})
        for ref in nodes
    }
    db.add_all(reversed(list(by_ref.values())))
    db.flush()
    db.add_all(
        Edge(
            workflow_id=workflow.id,
            source_node_id=None if source is None else by_ref[source].id,
            target_node_id=by_ref[target].id,
            branch=branch,
        )
        for source, target, branch in edges
    )
    db.commit()
    return workflow.id


def chain(*refs: str) -> tuple[list[str], list[tuple[str | None, str, str]]]:
    """The nodes and edges of trigger -> refs[0] -> refs[1] -> ..."""
    previous: list[str | None] = [None, *refs[:-1]]
    return list(refs), [(p, r, "out") for p, r in zip(previous, refs, strict=True)]


def record(
    monkeypatch: pytest.MonkeyPatch,
    branches: dict[str, str] | None = None,
    failing: frozenset[str] = frozenset(),
) -> Calls:
    """Replace run_reaction: record each call, return `{"from": key}` on the
    branch given in `branches` (default `out`), raise for the keys in `failing`."""
    calls: Calls = []

    async def reaction(
        key: str, params: dict[str, Any], user_id: int, previous: Any, **_: Any
    ) -> NodeResult:
        calls.append((key, previous))
        if key in failing:
            raise RuntimeError("service down")
        return NodeResult({"from": key}, (branches or {}).get(key, "out"))

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)
    return calls


def test_a_chain_runs_in_order_with_the_previous_output(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, *chain("first", "second"))
    calls = record(monkeypatch)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls == [("first", {"n": 1}), ("second", {"from": "first"})]


def test_every_node_on_the_same_branch_runs_with_the_parent_output(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(
        db,
        ["a", "b", "c"],
        [(None, "a", "out"), ("a", "b", "out"), ("a", "c", "out")],
    )
    calls = record(monkeypatch)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls[0] == ("a", {"n": 1})
    assert sorted(calls[1:]) == [("b", {"from": "a"}), ("c", {"from": "a"})]


def test_every_node_hanging_from_the_trigger_gets_the_event(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, ["a", "b"], [(None, "a", "out"), (None, "b", "out")])
    calls = record(monkeypatch)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert sorted(calls) == [("a", {"n": 1}), ("b", {"n": 1})]


@pytest.mark.parametrize(("taken", "ran"), [("true", "yes"), ("false", "no")])
def test_only_the_branch_taken_runs(
    db: Session,
    factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    taken: str,
    ran: str,
) -> None:
    workflow_id = add_workflow(
        db,
        ["if", "yes", "no", "after_yes"],
        [
            (None, "if", "out"),
            ("if", "yes", "true"),
            ("if", "no", "false"),
            ("yes", "after_yes", "out"),
        ],
    )
    calls = record(monkeypatch, branches={"if": taken})

    run_workflow(workflow_id, {"n": 1}, factory)

    keys = [key for key, _ in calls]
    assert keys == (["if", "yes", "after_yes"] if ran == "yes" else ["if", "no"])


def test_no_branch_ends_the_path(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, *chain("if", "never.reached"))
    calls: Calls = []

    async def reaction(
        key: str, params: Any, user_id: int, previous: Any, **_: Any
    ) -> NodeResult:
        calls.append((key, previous))
        return NodeResult({}, None)  # a false logic.if

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert [key for key, _ in calls] == ["if"]


def test_a_branch_with_no_node_ends_the_path(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(
        db, ["if", "yes"], [(None, "if", "out"), ("if", "yes", "true")]
    )
    calls = record(monkeypatch, branches={"if": "false"})

    run_workflow(workflow_id, {"n": 1}, factory)

    assert [key for key, _ in calls] == ["if"]


def test_a_failing_node_stops_only_its_own_subtree(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(
        db,
        ["fails", "below", "sibling", "below_sibling"],
        [
            (None, "fails", "out"),
            ("fails", "below", "out"),
            (None, "sibling", "out"),
            ("sibling", "below_sibling", "out"),
        ],
    )
    calls = record(monkeypatch, failing=frozenset({"fails"}))

    run_workflow(workflow_id, {"n": 1}, factory)

    assert sorted(key for key, _ in calls) == ["below_sibling", "fails", "sibling"]


def test_siblings_run_in_parallel(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, ["a", "b"], [(None, "a", "out"), (None, "b", "out")])
    started: list[str] = []
    both_started = asyncio.Event()

    async def reaction(key: str, *args: Any, **kwargs: Any) -> NodeResult:
        started.append(key)
        if len(started) == 2:
            both_started.set()
        # Each waits for the other: this only ends if they run at the same time.
        await asyncio.wait_for(both_started.wait(), timeout=2)
        return NodeResult({})

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert sorted(started) == ["a", "b"]


def test_deleted_workflow_runs_nothing(
    factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = record(monkeypatch)

    run_workflow(999, {"n": 1}, factory)

    assert calls == []


def test_turned_off_workflow_runs_nothing(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(db, *chain("never.reached"), enable=False)
    calls = record(monkeypatch)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert calls == []


def test_each_node_gets_the_event_and_the_outputs_above_it(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    workflow_id = add_workflow(
        db,
        ["a", "b", "c", "d"],
        [(None, "a", "out"), ("a", "b", "out"), ("b", "c", "out"), ("a", "d", "out")],
    )
    seen: dict[str, tuple[Any, dict[str, Any]]] = {}

    async def reaction(
        key: str, params: Any, user_id: int, previous: Any, **context: Any
    ) -> NodeResult:
        seen[key] = (context["trigger"], dict(context["nodes"]))
        return NodeResult({"from": key})

    monkeypatch.setattr(workflows_service, "run_reaction", reaction)

    run_workflow(workflow_id, {"n": 1}, factory)

    assert seen["a"] == ({"n": 1}, {})
    assert seen["b"] == ({"n": 1}, {"a": {"from": "a"}})
    assert seen["c"] == ({"n": 1}, {"a": {"from": "a"}, "b": {"from": "b"}})
    # d is a sibling of b: it never sees b's output.
    assert seen["d"] == ({"n": 1}, {"a": {"from": "a"}})
