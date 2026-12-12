# ADR-0009: Use APScheduler and worker threads inside the API process for hooks

- **Status:** Proposed
- **Date:** 2026-12-12
- **Deciders:** Pierrick Simon
- **Scope:** backend

## Context and problem

Hooks (workflow triggers: timers, new email, new file, ...) must be checked regularly, even with no client open. The scheduling pass is short: it reads the due rows of the `hooks` table and puts one check per hook in an in-memory queue (`app/modules/hooks/hook_queue.py`). Workers take the checks, call the action's `check` and `next_run` functions from the connectors registry ([ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md)), and save the hook's new state and `next_run_at`. The connectors are async (`httpx.AsyncClient`); the database code and the queue are synchronous.

A first version ran this pass in its own process, with its own `main()` loop and its own Docker Compose service. The code architecture ([docs/architecture.pdf](../architecture.pdf)) puts everything in one FastAPI deployable, with "APScheduler polling" in the `hooks` module. [ADR-0001](0001-use-python-fastapi-backend-stack.md) listed APScheduler as a proposal still to confirm.

## Decision drivers

- One deployable, as in the code architecture (3)
- Correct with one API process: no hook checked twice (3)
- No blocking of the API's event loop (2)
- Few moving parts for the team (2)

## Considered options

### Option 1: APScheduler 3.x `BackgroundScheduler` in the API process

- **Pros:** no extra container or entry point. Started and stopped with the API through the FastAPI lifespan. Jobs run in a thread pool, so the synchronous SQLAlchemy calls do not block the event loop. `max_instances=1` and `coalesce=True` stop a slow pass from piling up.
- **Cons:** a new dependency. Each API process starts its own scheduler. APScheduler 3.x has no type hints (mypy override needed).

### Option 2: Separate scheduler process with its own loop (previous version)

- **Pros:** no dependency; isolated from the API.
- **Cons:** one more container and entry point, against the one-deployable architecture.

### Option 3: System cron or pg_cron

- **Pros:** scheduling handled outside Python.
- **Cons:** system cron needs a cron daemon in the image and has a 1-minute granularity. pg_cron needs another PostgreSQL image and moves logic into SQL.

## Decision

We choose **option 1: APScheduler 3.x (`BackgroundScheduler`) inside the API process**, pinned to `>=3.11,<4` (4.0 has a different API). It runs `schedule_due_hooks()` (`app/modules/hooks/service.py`) every `TICK_SECONDS` (`app/core/scheduler.py`), started and stopped by the lifespan in `app/main.py`.

The queue is emptied by **worker threads in the same process** (`app/core/worker.py`, `WORKER_COUNT` threads), also started and stopped by the lifespan. Each worker takes a check, runs `run_hook_check()` (`app/modules/hooks/service.py`), then marks it done:

- the async connector is run with `asyncio.run()`, with no database connection open during the call;
- the new state and the next run are saved; a next run of `None` is saved as a NULL `next_run_at` (the action will never run again), and `enable` stays the user's switch;
- a failed check keeps the old state (no event lost) and still moves to the next run; invalid params set `next_run_at` to NULL.

The scheduler does not move `next_run_at`: the worker does, after the check. Until then, the hook stays pending in the queue, and the scheduler skips pending hooks (`exclude_ids`).

Worker threads were chosen over asyncio tasks on the API's event loop: the queue and the database calls are blocking, so tasks would need an `asyncio.Queue` with a thread-safe hand-off from the scheduler and `to_thread` around every database call.

## Consequences

### Positive

- One process and one container for the backend, as in the code architecture.
- Inside a process, a hook is never checked twice at the same time: it stays pending in the queue until its worker is done.
- A slow service only keeps one worker thread busy; the API's event loop is never blocked.
- The scheduler restarts with the API, with no extra service to monitor.

### Negative

- **Only one API process is supported.** `next_run_at` moves only after the check, and the pending set is per process, so with several Uvicorn workers or replicas, the same due hook can be checked by each process (duplicate events). Running several processes needs a cross-process claim first (for example moving `next_run_at` in the scheduler again, or an advisory lock).
- If the API is down, no hook is scheduled. Checks still in the in-memory queue when the API stops are lost: they are not retried, but each hook comes back at its next `next_run_at`.
- Each API process has its own queue, so the work is not shared between processes: a busy process cannot hand checks over to an idle one.
- APScheduler 3.x is untyped: `apscheduler.*` is excluded from mypy's import checks.
- If a check fails every time (service down), the hook is retried at its normal cadence forever. Errors are not logged yet: logging is still to add.
- The hooks module only detects events: each one is handed to `run_workflow()` of the workflows module, which owns the run (nodes, order, and later the execution history). This happens before the new state is saved, so a crash in between replays the events at the next check: REActions may run twice (they should be idempotent), but no event is lost.
- A failing REAction node stops the rest of that event's chain and is not retried.
- The tests do not run the lifespan (`TestClient(app)` without `with`). A test that uses `with TestClient(app)` starts the scheduler and the workers, which need a database.

### Neutral

- The queue was first a PostgreSQL `jobs` table; it was replaced by the in-memory queue, and the table is dropped by the migration `f1a2b3c4d5e6`.

## Links

- Evidence: [APScheduler 3.x user guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html), [docs/architecture.pdf](../architecture.pdf)
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0002](0002-use-postgresql-persistence-stack.md), [ADR-0007](0007-use-modular-monolith-with-workers-backend-architecture.md), [ADR-0008](0008-keep-models-central-and-queries-in-their-module.md)
