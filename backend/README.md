# backend-area

AREA application server: Python + FastAPI, managed with [uv](https://docs.astral.sh/uv/).

Stack choices: [spikes/backend/DECISION.md](../spikes/backend/DECISION.md) and [ADR-0001](../docs/adr/0001-use-python-fastapi-backend-stack.md).

## Setup

All configuration lives in the `.env` file at the **repository root** (not in `backend/`).

1. From the repository root, create your `.env` from the example:

   ```bash
   cp .env.example .env
   ```

2. Generate a secret for signing tokens and set it as `SECRET_KEY` in `.env`:

   ```bash
   python -c "import secrets; print(secrets.token_hex(48))"
   ```

   It must be at least 48 characters long (HS384), otherwise the backend refuses to start.
   Each environment (dev, prod) must use its own `SECRET_KEY`. Changing it invalidates all existing tokens.

3. Start the backend, from the repository root:

   ```bash
   docker compose up backend
   ```

   This starts the `db` container, applies the migrations and serves the API on http://localhost:8000 with auto-reload.

### Running the backend outside Docker

Docker compose passes the root `.env` to the backend container. Outside Docker, nothing loads it for you: the settings only read environment variables (and a `.env` in the current directory, which `backend/` does not have). Export the variables first:

```bash
docker compose up -d db                 # from the repository root: database only
cd backend
uv sync
set -a; . ../.env; set +a; export POSTGRES_HOST=localhost
uv run fastapi dev
```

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

To add a REAction to the platform, follow [app/modules/connectors/ADD_AND_RUN_REACTIONS.md](../docs/backend/ADD_AND_RUN_REACTIONS.md).

To add an action, follow [ADD_AND_RUN_ACTIONS.md](../docs/backend/ADD_AND_RUN_ACTIONS.md).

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
uv run alembic check             # fail if the models changed without a migration
```

### Migrations in CI

The pytest tests build their database from the models, not from the migrations. The `migrations` job in `.github/workflows/test.yml` tests the migrations on a throwaway PostgreSQL: it runs `alembic upgrade head`, then `alembic check`, then `alembic downgrade base`. It fails if a migration crashes, if a model changed without a migration, or if a downgrade is broken.

## Authentication

Users register with an email and a password, then log in to get a JWT access token (OAuth2 password flow with a Bearer token).

| Route | Request | Responses |
|---|---|---|
| `POST /auth/register` | JSON: `{"email": "...", "password": "..."}` | `201` the created user (`id`, `email`, `is_active`, `is_superuser`, `created_at`)<br>`409` email already registered<br>`422` invalid body |
| `POST /auth/login` | Form data: `username` (the **email**), `password` | `200` `{"access_token": "...", "token_type": "bearer"}`<br>`401` wrong email or password, or inactive account |

- **Email**: must be a valid address (at most 254 characters). Emails are case-insensitive: they are stored in lowercase, so `Alice@example.com` and `alice@example.com` are the same account, at registration and at login.
- **Password**: 8 to 128 characters. Only its hash is stored (`pwdlib`), it is never returned.
- **Login field name**: the OAuth2 standard calls the field `username`, but it holds the user's email.
- **Inactive accounts** (`is_active = false`) cannot log in.

### Using the token

Send it in the `Authorization` header of each request:

```
Authorization: Bearer <access_token>
```

The token is signed with `SECRET_KEY` (HS384) and expires after `ACCESS_TOKEN_EXPIRE_MINUTES` (default: 30). There is no refresh token or logout yet: once it expires, log in again.

In Swagger (`/docs`), click **Authorize**, enter your email in `username` and your password: Swagger logs in and adds the header to every request.

With curl:

```bash
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email": "alice@example.com", "password": "correct-horse"}'

curl -X POST http://localhost:8000/auth/login \
  -d 'username=alice@example.com&password=correct-horse'
```

### Protecting a route

Add a `CurrentUser` parameter (`app/dependencies.py`). FastAPI checks the token and passes the logged-in user, or answers `401` if the token is missing, invalid or expired, or the account is inactive:

```python
from ..dependencies import CurrentUser


@router.get("/something")
def read_something(current_user: CurrentUser) -> ...: ...
```

For an admin-only route, use `CurrentSuperuser` instead. It does the same checks, then answers `403` if the user is not an admin:

```python
from ..dependencies import CurrentSuperuser


@router.get("/admin-thing")
def read_admin_thing(admin: CurrentSuperuser) -> ...: ...
```

### Admins

A user is an admin when `is_superuser` is `true`. New accounts are never admins, and the API cannot make anyone an admin: `UserCreate` has no `is_superuser` field, so it cannot be set at registration.

Admin-only routes:

| Route | Responses |
|---|---|
| `GET /users/?skip=0&limit=100` | `200` list of users, ordered by `id` (`limit` between 1 and 100)<br>`401` not logged in<br>`403` not an admin |

To make an existing user an admin, update the database directly, from the repository root:

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "UPDATE users SET is_superuser = true WHERE email = '\''alice@example.com'\'';"'
```

The change applies to the user's next request, no new login needed.

### Where the code lives

| File | Content |
|---|---|
| `app/routers/auth.py` | `/auth/register` and `/auth/login` routes |
| `app/routers/users.py` | `/users/me` and the admin-only `GET /users/` |
| `app/core/security.py` | password hashing, JWT creation and decoding |
| `app/core/config.py` | `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, algorithm |
| `app/dependencies.py` | `CurrentUser`, `CurrentSuperuser` and `DbSession` dependencies |
| `app/schemas/users.py` | `UserCreate` (request body) and `UserRead` (response) |
| `app/models/user.py` | `User` database model |
