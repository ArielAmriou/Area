# ADR-0009: Use APScheduler inside the API process to schedule hook checks

- **Status:** Proposed
- **Date:** 2026-12-10
- **Deciders:** Pierrick Simon
- **Scope:** backend

## Context and problem

Hooks (workflow triggers: timers, new email, new file, ...) must be checked regularly, even with no client open. The scheduling pass is short: it reads the due rows of the `hooks` table and moves their `next_run_at` forward in one transaction, then puts one check per hook in an in-memory queue (`app/modules/hooks/hook_queue.py`) consumed by the workers.

A first version ran this pass in its own process, with its own `main()` loop and its own Docker Compose service. The code architecture ([docs/architecture.pdf](../architecture.pdf)) puts everything in one FastAPI deployable, with "APScheduler polling" in the `hooks` module. [ADR-0001](0001-use-python-fastapi-backend-stack.md) listed APScheduler as a proposal still to confirm.

## Decision drivers

- One deployable, as in the code architecture (3)
- Correct with several API processes: no hook queued twice (3)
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

We choose **option 1: APScheduler 3.x (`BackgroundScheduler`) inside the API process**, pinned to `>=3.11,<4` (4.0 has a different API). It runs `schedule_due_hooks()` (`app/modules/hooks/service.py`) every 5 seconds (`app/core/scheduler.py`), started and stopped by the lifespan in `app/main.py`.

## Consequences

### Positive

- One process and one container for the backend, as in the code architecture.
- Several API processes are safe: `FOR UPDATE SKIP LOCKED` and the `next_run_at` update stop two processes from taking the same hook in the same pass. Inside a process, the queue holds each hook at most once.
- The scheduler restarts with the API, with no extra service to monitor.

### Negative

- With N API processes, the pass runs N times every tick. The extra passes find nothing to do, but still query the database.
- If the API is down, no hook is scheduled. Checks still in the in-memory queue when the API stops are lost: they are not retried, but each hook comes back at its next `next_run_at`.
- Each API process has its own queue, so the work is not shared between processes: a busy process cannot hand checks over to an idle one.
- APScheduler 3.x is untyped: `apscheduler.*` is excluded from mypy's import checks.
- The tests do not run the lifespan (`TestClient(app)` without `with`). A test that uses `with TestClient(app)` starts the scheduler, which needs a database.

### Neutral

- The workers that consume the queue are not decided by this ADR.
- The queue was first a PostgreSQL `jobs` table; it was replaced by the in-memory queue, and the table is dropped by the migration `f1a2b3c4d5e6`.
- If a single scheduler is needed later (many replicas), a PostgreSQL advisory lock can guard `schedule_due_hooks()`.

## Links

- Evidence: [APScheduler 3.x user guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html), [docs/architecture.pdf](../architecture.pdf)
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0002](0002-use-postgresql-persistence-stack.md), [ADR-0007](0007-use-modular-monolith-with-workers-backend-architecture.md), [ADR-0008](0008-keep-models-central-and-queries-in-their-module.md)
