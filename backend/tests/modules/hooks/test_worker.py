"""The worker: run_hook_check() on a real (SQLite) database, and worker_loop()."""

import datetime as dt
import threading
from typing import Any

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.core.worker import worker_loop
from app.models.hook import Hook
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


def fake_check(events: list[dict[str, Any]]) -> Any:
    async def check(*args: Any) -> Any:
        return events, {"seen": len(events)}

    return check


def test_each_event_is_handed_to_the_workflow(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db)
    runs: list[tuple[int, dict[str, Any]]] = []

    def run_workflow(workflow_id: int, event: dict[str, Any], *args: Any) -> None:
        runs.append((workflow_id, event))

    monkeypatch.setattr(hooks_service, "check_action", fake_check([{"n": 1}, {"n": 2}]))
    monkeypatch.setattr(hooks_service, "run_workflow", run_workflow)

    run_hook_check(check_of(hook), factory)

    assert runs == [(hook.workflow_id, {"n": 1}), (hook.workflow_id, {"n": 2})]
    assert reload(db, hook).state == {"seen": 2}


def test_no_event_runs_no_workflow(
    db: Session, factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = add_hook(db)

    def run_workflow(*args: Any) -> None:
        raise AssertionError("ran the workflow with no event")

    monkeypatch.setattr(hooks_service, "check_action", fake_check([]))
    monkeypatch.setattr(hooks_service, "run_workflow", run_workflow)

    run_hook_check(check_of(hook), factory)
