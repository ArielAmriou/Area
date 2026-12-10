# backend-area

AREA application server: Python + FastAPI, managed with [uv](https://docs.astral.sh/uv/).

Stack choices: [spikes/backend/DECISION.md](../spikes/backend/DECISION.md) and [ADR-0001](../docs/adr/0001-use-python-fastapi-backend-stack.md).

## Scripts

```bash
uv sync                  # install dependencies (creates .venv)
uv run fastapi dev       # dev server with auto-reload on http://127.0.0.1:8000
uv run fastapi run       # production server
uv run pytest            # tests
uv run ruff check        # lint
uv run ruff format       # format
uv run mypy app          # type check
```

API docs: `/docs` (Swagger UI), `/redoc` (Redoc), `/openapi.json`.

Add a dependency with `uv add <package>` (`uv add --dev <package>` for dev tools).

Code is organised by domain: `app/core/` (database, shared code), `app/models/` (all database tables) and `app/modules/<domain>/` (router, services of one domain). Routes are declared with `APIRouter` in `app/modules/<domain>/router.py`, exposed by the module's `__init__.py`, and registered in `app/main.py` with `app.include_router()`.

## Scheduler

The app scheduler (`app/core/scheduler.py`) runs inside the API process, with [APScheduler](https://apscheduler.readthedocs.io/en/3.x/) 3.x. The FastAPI lifespan in `app/main.py` starts it with the server and stops it on shutdown, so there is no separate process or container.

Every 5 seconds, it calls `schedule_due_hooks()` from the hooks module (`app/modules/hooks/service.py`), which:

1. selects the enabled hooks whose `next_run_at` has passed (`FOR UPDATE SKIP LOCKED`), and moves their `next_run_at` one minute ahead, in one transaction;
2. after the commit, puts one `HookCheck` per hook in the in-memory queue `hook_queue` (`app/modules/hooks/hook_queue.py`).

The queue is a thread-safe FIFO that holds each hook at most once: a hook stays pending from `put()` until a worker calls `done()`, so a hook whose check is still waiting or running is not queued again. Workers take checks with `hook_queue.get(timeout=...)`.

The queue lives in memory: checks still waiting when the API stops are lost. They are not retried, but each hook comes back at its next `next_run_at`. Each API process (Uvicorn workers or replicas) has its own scheduler and its own queue. The row locks stop two processes from taking the same hook in the same pass.

The settings are constants: `TICK_SECONDS` in `app/core/scheduler.py`, `HOOK_INTERVAL` and `BATCH_SIZE` in `app/modules/hooks/service.py`. APScheduler runs the job in a thread (`BackgroundScheduler`), so the synchronous database calls do not block the API. A pass never overlaps the previous one (`max_instances=1`). If a pass fails (for example, migrations not applied yet), APScheduler logs the error and the next tick retries.

The tests create `TestClient(app)` without `with`, so the lifespan, and the scheduler, do not run in tests.

Workers are not written yet: checks stay in the queue, so each hook gets at most one pending check. A worker must call `hook_queue.done(check)` once a check is finished.

## Database

PostgreSQL runs in the `db` container. The connection (`app/core/database.py`) is built from the `POSTGRES_*` variables in the root `.env`, read and validated by `app/core/config.py`. `POSTGRES_PASSWORD` is required.
`POSTGRES_HOST=db` works inside docker compose; to run commands from your machine, use `POSTGRES_HOST=localhost`.

## Migrations

The schema is managed with [Alembic](https://alembic.sqlalchemy.org/). Migration files live in `migrations/versions/` and must be committed.

`docker compose up` applies them automatically: once the `db` healthcheck passes, the backend container runs `alembic upgrade head` before starting the server. To apply a migration you just pulled or created, restart it: `docker compose restart backend`.

Running Alembic from your machine (database in docker), run this first in your shell:

```bash
set -a; . ../.env; set +a; export POSTGRES_HOST=localhost
```

Or run the same commands inside the backend container: `docker compose exec backend uv run alembic ...`

### Make a migration

1. Create or change a model in `app/models/`, one file per table. Models inherit from `Base` (`app/core/database.py`):

   ```python
   from sqlalchemy.orm import Mapped, mapped_column

   from app.core.database import Base


   class User(Base):
       __tablename__ = "users"

       id: Mapped[int] = mapped_column(primary_key=True)
       email: Mapped[str] = mapped_column(unique=True)
   ```

2. For a new model, import it in `app/models/__init__.py` (otherwise Alembic doesn't see it):

   ```python
   from app.models.user import User
   ```

3. Generate the migration. Alembic compares the models with the database:

   ```bash
   uv run alembic revision --autogenerate -m "create users table"
   ```

4. Read the new file in `migrations/versions/` and fix it if needed. Autogenerate misses some changes, for example a renamed column shows up as a drop + add.
5. Apply it:

   ```bash
   uv run alembic upgrade head
   ```

### Other commands

```bash
uv run alembic upgrade head      # apply all pending migrations (docker compose does it on start)
uv run alembic downgrade -1      # undo the last migration
uv run alembic current           # migration the database is at
uv run alembic history           # list all migrations
```
