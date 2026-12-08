# backend-area

AREA application server: Python + FastAPI, managed with [uv](https://docs.astral.sh/uv/).

Stack choices: [spikes/backend/DECISION.md](../spikes/backend/DECISION.md) and [ADR-0001](../docs/adr/0001-use-python-fastapi-backend-stack.md).

## Scripts

```bash
uv sync                  # install dependencies (creates .venv)
uv run fastapi dev       # dev server with auto-reload on http://127.0.0.1:8000
uv run fastapi run       # production server
uv run python -m app.scheduler   # scheduler (background process)
uv run pytest            # tests
uv run ruff check        # lint
uv run ruff format       # format
uv run mypy app          # type check
```

API docs: `/docs` (Swagger UI), `/redoc` (Redoc), `/openapi.json`.

Add a dependency with `uv add <package>` (`uv add --dev <package>` for dev tools).

Code is organised by domain: `app/core/` (database, shared code), `app/models/` (all database tables) and `app/modules/<domain>/` (router, services of one domain). Routes are declared with `APIRouter` in `app/modules/<domain>/router.py`, exposed by the module's `__init__.py`, and registered in `app/main.py` with `app.include_router()`.

## Scheduler

`app/scheduler.py` runs as its own process (the `scheduler` service in docker compose), separate from the API.

Every 5 seconds, in one transaction, it:

1. selects the enabled hooks whose `next_run_at` has passed (`FOR UPDATE SKIP LOCKED`);
2. inserts one `hook` job per hook into `jobs`. The unique index `uq_jobs_pending_hook` skips a hook that already has a queued or running job;
3. moves each hook's `next_run_at` one minute ahead.

The settings (`TICK_SECONDS`, `HOOK_INTERVAL`, `BATCH_SIZE`) are constants at the top of the file. If a pass fails (for example, migrations not applied yet), the error is logged and the next tick retries.

The scheduler does not reload on save: after changing its code, run `docker compose restart scheduler`. Logs: `docker compose logs -f scheduler`.

Workers are not written yet: jobs stay in `jobs`, so each hook gets at most one job. A worker must delete a job from `jobs` once it is finished.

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
