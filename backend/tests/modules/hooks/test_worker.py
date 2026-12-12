"""The worker: run_hook_check() on a real (SQLite) database, and worker_loop()."""

import datetime as dt
import threading
from typing import Any

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.core.worker import worker_loop
from app.models.hook import Hook
from app.models.node import Node
from app.models.user import User
from app.models.workflow import Workflow
from app.modules.hooks import HookCheck, run_hook_check
from app.modules.hooks import service as hooks_service
from app.modules.hooks.hook_queue import HookQueue

NOW = dt.datetime.now(dt.UTC)


@pytest.fixture
def factory(db: Session) -> sessionmaker[Session]:
    """Sessions on the test database, as the worker opens them."""
    return sessionmaker(bind=db.get_bind(), expire_on_commit=False)


def add_hook(db: Session, **fields: Any) -> Hook:
    user = User(email="worker@example.com", hashed_password="x")
    db.add(user)
    db.flush()
    workflow = Workflow(user_id=user.id, name="test")
    db.add(workflow)
    db.flush()
    values: dict[str, Any] = {
        "type": "timer.every",
        "params": {"type": "minutes", "minutes": 5},
        "next_run_at": NOW,
    }
    hook = Hook(workflow_id=workflow.id, **(values | fields))
    db.add(hook)
    db.commit()
    return hook


def reload(db: Session, hook: Hook) -> Hook:
    db.expire_all()
    found = db.get(Hook, hook.id)
    assert found is not None
    return found


def check_of(hook: Hook) -> HookCheck:
    return HookCheck(hook_id=hook.id, workflow_id=hook.workflow_id)


def as_utc(value: dt.datetime | None) -> dt.datetime:
    """SQLite gives naive datetimes: read them as UTC."""
    assert value is not None
    return value if value.tzinfo else value.replace(tzinfo=dt.UTC)


def test_recurring_hook_moves_to_its_next_run(
    db: Session, factory: sessionmaker[Session]
) -> None:
    hook = add_hook(db)

    run_hook_check(check_of(hook), factory)

    next_run = as_utc(reload(db, hook).next_run_at)
    assert NOW + dt.timedelta(minutes=4) < next_run < NOW + dt.timedelta(minutes=6)


def test_finished_one_off_hook_gets_null_next_run(
    db: Session, factory: sessionmaker[Session]
) -> None:
    past = (NOW - dt.timedelta(minutes=1)).isoformat()
    hook = add_hook(db, type="timer.once", params={"type": "at", "at": past})

    run_hook_check(check_of(hook), factory)

    saved = reload(db, hook)
    assert saved.next_run_at is None
    assert saved.enable  # the user's switch is left alone


def test_invalid_params_stop_the_hook(
    db: Session, factory: sessionmaker[Session]
) -> None:
    hook = add_hook(db, params={"type": "minutes", "minutes": 0})

    run_hook_check(check_of(hook), factory)

    assert reload(db, hook).next_run_at is None


def test_failed_check_keeps_state_and_still_moves_next_run(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db, state={"last_id": 41})

    async def service_down(*args: Any) -> Any:
        raise RuntimeError("service down")

    monkeypatch.setattr(hooks_service, "check_action", service_down)

    run_hook_check(check_of(hook), factory)

    saved = reload(db, hook)
    assert saved.state == {"last_id": 41}
    assert as_utc(saved.next_run_at) > NOW


def test_disabled_hook_is_not_checked(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db, enable=False)

    async def must_not_run(*args: Any) -> Any:
        raise AssertionError("checked a disabled hook")

    monkeypatch.setattr(hooks_service, "check_action", must_not_run)

    run_hook_check(check_of(hook), factory)

    assert as_utc(reload(db, hook).next_run_at) == as_utc(NOW)


def test_worker_loop_marks_checks_done_even_when_they_crash() -> None:
    checks = HookQueue()
    stop = threading.Event()
    item = HookCheck(hook_id=1, workflow_id=1)
    checks.put(item)

    def crash(check: HookCheck) -> None:
        stop.set()  # end the loop after this check
        raise RuntimeError("boom")

    worker_loop(stop, checks, crash)

    assert len(checks) == 0
    assert checks.put(item)  # no longer pending: it can be queued again


def add_nodes(db: Session, hook: Hook, *keys: str) -> None:
    """Nodes at positions 0, 1... in `keys` order, inserted in reverse order."""
    for position, key in reversed(list(enumerate(keys))):
        db.add(
            Node(
                workflow_id=hook.workflow_id,
                position=position,
                type=key,
                params={"content": key},
            )
        )
    db.commit()


def fake_check(events: list[dict[str, Any]]) -> Any:
    async def check(*args: Any) -> Any:
        return events, {"seen": len(events)}

    return check


def test_each_event_runs_the_nodes_in_order_with_the_previous_output(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db)
    add_nodes(db, hook, "first", "second")
    calls: list[tuple[str, dict[str, Any] | None]] = []

    async def reaction(
        key: str, params: dict[str, Any], user_id: int, previous: Any
    ) -> dict[str, Any]:
        calls.append((key, previous))
        return {"from": key}

    monkeypatch.setattr(hooks_service, "check_action", fake_check([{"n": 1}, {"n": 2}]))
    monkeypatch.setattr(hooks_service, "run_reaction", reaction)

    run_hook_check(check_of(hook), factory)

    assert calls == [
        ("first", {"n": 1}),
        ("second", {"from": "first"}),
        ("first", {"n": 2}),
        ("second", {"from": "first"}),
    ]
    assert reload(db, hook).state == {"seen": 2}


def test_failing_node_stops_its_chain_but_not_the_other_events(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db)
    add_nodes(db, hook, "fails", "never.reached")
    calls: list[str] = []

    async def reaction(key: str, *args: Any) -> dict[str, Any]:
        calls.append(key)
        raise RuntimeError("service down")

    monkeypatch.setattr(hooks_service, "check_action", fake_check([{"n": 1}, {"n": 2}]))
    monkeypatch.setattr(hooks_service, "run_reaction", reaction)

    run_hook_check(check_of(hook), factory)

    assert calls == ["fails", "fails"]
    saved = reload(db, hook)
    assert saved.state == {"seen": 2}
    assert as_utc(saved.next_run_at) > NOW


def test_no_event_runs_no_reaction(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db)
    add_nodes(db, hook, "must.not.run")

    async def reaction(*args: Any) -> dict[str, Any]:
        raise AssertionError("ran a reaction with no event")

    monkeypatch.setattr(hooks_service, "check_action", fake_check([]))
    monkeypatch.setattr(hooks_service, "run_reaction", reaction)

    run_hook_check(check_of(hook), factory)
