"""Hook scheduling and checking.

- schedule_due_hooks() is run every few seconds by the app scheduler
  (app/core/scheduler.py): it puts the due hooks in the in-memory hook queue.
- run_hook_check() is run by the workers (app/core/worker.py) for each check
  they take from the queue: it checks the action and saves its next run.
"""

import asyncio
import datetime as dt
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.modules.connectors import check_action, next_run_at, run_reaction
from app.modules.workflows import get_workflow_nodes, get_workflow_user_id

from .hook_queue import HookCheck, hook_queue
from .repository import get_due_hooks, get_hook, save_hook_run

BATCH_SIZE = 500
"""Most hooks queued in one pass."""


def schedule_due_hooks() -> int:
    """Queue a check for every due hook that is not already queued.

    next_run_at is left as it is: the worker moves it once the check is done.
    Until then, the hook stays in the queue's pending set, so the next passes
    do not queue it again. Returns the number of checks queued.
    """
    with SessionLocal() as db:
        hooks = get_due_hooks(db, BATCH_SIZE, exclude_ids=hook_queue.pending_ids())
        checks = [HookCheck(hook_id=h.id, workflow_id=h.workflow_id) for h in hooks]
    return sum(hook_queue.put(check) for check in checks)


def run_hook_check(
    check: HookCheck, session_factory: sessionmaker[Session] = SessionLocal
) -> None:
    """Check one hook's action, run the workflow for each event, then save.

    - The check runs with no database connection open, since it may call an
      external service.
    - If the check fails (service down...), the old state is kept, so no event
      is lost, and the hook is still moved to its next run.
    - If the hook's type or params are invalid (ValueError), no run can ever
      work: next_run_at is set to NULL and the hook stops.
    - A next run of None (for example a `timer.once` that fired) is saved as a
      NULL next_run_at: the hook is never due again.
    - Each event runs the workflow's REAction nodes once (see _run_reactions),
      before the new state is saved: if the process stops in between, the
      events come back at the next check instead of being lost.
    """
    with session_factory() as db:
        hook = get_hook(db, check.hook_id)
        if hook is None or not hook.enable or hook.next_run_at is None:
            return
        user_id = get_workflow_user_id(db, hook.workflow_id)
        if user_id is None:
            return
        key, params, state = hook.type, dict(hook.params), dict(hook.state)
        created_at = hook.created_at
        nodes = [
            (node.type, dict(node.params))
            for node in get_workflow_nodes(db, hook.workflow_id)
        ]

    events: list[dict[str, Any]] = []
    try:
        events, state = asyncio.run(check_action(key, params, user_id, state))
    except ValueError:
        _save(session_factory, check.hook_id, state, None)
        return
    except Exception:  # noqa: BLE001, S110
        pass

    if events and nodes:
        asyncio.run(_run_reactions(nodes, user_id, events))

    try:
        next_run = next_run_at(key, params, dt.datetime.now(dt.UTC), created_at)
    except ValueError:
        next_run = None
    _save(session_factory, check.hook_id, state, next_run)


async def _run_reactions(
    nodes: list[tuple[str, dict[str, Any]]],
    user_id: int,
    events: list[dict[str, Any]],
) -> None:
    """Run the REAction nodes once per event, in position order.

    The first node gets the event as its previous node, and each next node gets
    the output of the one before. A failing node stops the rest of that event's
    chain, since the next nodes depend on its output; the other events still run.
    """
    for event in events:
        previous: dict[str, Any] = event
        for reaction, reaction_params in nodes:
            try:
                previous = await run_reaction(
                    reaction, reaction_params, user_id, previous
                )
            except Exception:  # noqa: BLE001
                break


def _save(
    session_factory: sessionmaker[Session],
    hook_id: int,
    state: dict[str, object],
    next_run: dt.datetime | None,
) -> None:
    with session_factory.begin() as db:
        save_hook_run(db, hook_id, state, next_run)
