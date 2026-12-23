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

## Scheduler and workers

Hooks are checked inside the API process, with no separate container. The FastAPI lifespan in `app/main.py` starts the workers, then the scheduler, and stops them in the reverse order. Design: [ADR-0009](../docs/adr/0009-use-apscheduler-in-api-process-for-hooks.md).

**Scheduler** (`app/core/scheduler.py`, [APScheduler](https://apscheduler.readthedocs.io/en/3.x/) 3.x): every `TICK_SECONDS`, it calls `schedule_due_hooks()` (`app/modules/hooks/service.py`). That function puts one `HookCheck` in the in-memory queue `hook_queue` (`app/modules/hooks/hook_queue.py`) for each enabled hook whose `next_run_at` has passed and that is not already pending. It does not change `next_run_at`.

**Workers** (`app/core/worker.py`, `WORKER_COUNT` threads): each one takes a check from the queue, runs `run_hook_check()`, then calls `hook_queue.done()` (always, even if the check crashed). `run_hook_check()`:

1. loads the hook, and the workflow owner's `user_id` through the workflows module;
2. runs the action's `check` (`check_action`, async, through `asyncio.run`) with the hook's `state`;
3. computes the next run (`next_run_at` of the registry) from now;
4. saves the new `state` and `next_run_at` in one transaction.

| Case | `state` | `next_run_at` |
|---|---|---|
| check OK | new state | next run |
| action over (`next_run` returns `None`, e.g. `timer.once`) | new state | NULL: never due again, `enable` unchanged |
| check failed (service down...) | old state, so no event is lost | next run |
| invalid type or params (`ValueError`) | old state | NULL: the hook stops |

The hooks module only detects events: it hands each one to `run_workflow(workflow_id, event)` from the workflows module (`app/modules/workflows/service.py`), which owns everything about a run (the nodes, their order, and later the execution history). `run_workflow()` runs the workflow's REAction nodes (`nodes` table), following their links (`edges` table) from the trigger. The nodes hanging from the trigger get the event as `previous_node`, and each next node gets the output of its parent (`run_reaction`, placeholders filled by `link_previous_to_next.py`). After a node, only the nodes on the branch it took run; a false `logic.if` ends that path. Sibling nodes run in parallel. A failing node stops its own subtree only; the other branches and the other events still run. The workflows run before the new state is saved: if the API stops in between, the events come back at the next check (they may run twice, never zero times).

The queue lives in memory: checks still waiting when the API stops are lost, but each hook comes back at its `next_run_at`. **Run a single API process**: with several Uvicorn workers or replicas, a due hook can be checked by each process.

Nothing is logged yet: a failed check is silent (logging is still to add). To see that hooks run, watch `next_run_at` move in the `hooks` table.

The tests create `TestClient(app)` without `with`, so the lifespan, the scheduler and the workers do not run in tests. `run_hook_check()` takes a `session_factory`, so `tests/modules/hooks/test_worker.py` runs it on the SQLite test database.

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

## Catalogue of services, actions and REActions

The server describes what a workflow can use, so the clients never hard-code it
(`app/modules/connectors/router.py`). Everything is read from the registry
(`app/modules/connectors/registry.py`): a new action or REAction appears here on its own.

| Route | Login | Returns |
|---|---|---|
| `GET /actions` | required | the actions (triggers), as a flat list sorted by key |
| `GET /reactions` | required | the REActions, as a flat list sorted by key |
| `GET /about.json` | none | service discovery: every service with its actions and REActions |

An item of `/actions` and `/reactions`:

| Field | Content |
|---|---|
| `key` | identifier saved in the database, `<service>.<name>` (for example `timer.every`) |
| `service` | the service it belongs to (`timer`) |
| `name`, `description` | what the user sees |
| `params_schema` | JSON Schema of the parameters, to build the form and check the input |
| `branches` | the outputs the next steps can hang from: `["out"]` for most, `["true"]` for `logic.if`. Always `["out"]` for an action |

`/about.json` groups the same items by service:

```json
{
  "version": 1,
  "services": [
    {
      "name": "discord",
      "actions": [],
      "reactions": [{"key": "discord.post_message", "service": "discord", "...": "..."}]
    }
  ]
}
```

`version` is the version of this shape: it is raised when the shape changes.

For `/actions` and `/reactions`, log in first (see [Authentication](#authentication)). In Swagger
(`/docs`), click **Authorize**; with curl:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -d 'username=alice@example.com&password=correct-horse' | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
curl http://localhost:8000/actions -H "Authorization: Bearer $TOKEN"
```

## Workflows

| Route | Login | Body | Returns |
|---|---|---|---|
| `GET /workflows/?skip=0&limit=100` | required | none | the workflows of the logged-in user, ordered by `id` (`limit` between 1 and 100) |
| `GET /workflows/{id}` | required | none | one whole workflow of the logged-in user: `id`, `name`, `enable`, `created_at`, `updated_at`, `action` (`null` if none), `nodes` and `edges`<br>`404` if it does not exist **or belongs to someone else** |
| `PATCH /workflows/{id}` | required | JSON: `{"name": "Evening"}`, `{"enable": false}` or both | the workflow, renamed or turned on/off; its action, nodes and edges are kept<br>`404` if it does not exist **or belongs to someone else**<br>`422` invalid name |
| `DELETE /workflows/{id}` | required | none | `204` no content: the workflow, its action, its nodes, its edges and its history are deleted, and the action is not checked any more<br>`404` if it does not exist **or belongs to someone else** |
| `POST /workflows/` | required | JSON: `{"name": "Morning"}` (1 to 50 characters, spaces around are removed) | `201` the created workflow<br>`422` invalid name |

Each workflow has `id`, `name`, `enable`, `created_at` and `updated_at`. The user comes from the
token (`Authorization: Bearer ...`): the client sends no email or id, so nobody can read the
workflows of someone else, and the body of a `POST` cannot choose the owner. `GET /workflows/` lists the workflows without their content; `GET /workflows/{id}` returns one with its action, nodes and edges, in the same shape as the answer of `PUT /workflows/{id}` (below), so a client can load a workflow, edit it and send it back. Without a valid
token, the answer is `401`. A new workflow is empty: its action and its nodes are set when it is saved with `PUT` (below). To only rename it or turn it on/off, use `PATCH`.

### Update a workflow

`PUT /workflows/{id}` saves the whole content of a workflow: its name, its action (the trigger)
and its REActions as a tree of nodes linked by edges ([ADR-0015](../docs/adr/0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md)).
Login required.

#### Body

```json
{
  "name": "Morning",
  "enable": true,
  "action": {"type": "timer.every", "params": {"type": "day", "time": "08:00", "timezone": "Europe/Paris"}},
  "nodes": [
    {"id": "check", "type": "logic.if", "params": {"left": "{{previous.subject}}", "operator": "contains", "right": "invoice"}},
    {"id": "discord", "type": "discord.post_message", "params": {"content": "Invoice: {{previous.subject}}"}},
    {"id": "telegram", "type": "telegram.send_message", "params": {"chat_id": "123456789", "text": "Invoice received"}}
  ],
  "edges": [
    {"source": "trigger", "target": "check"},
    {"source": "check", "target": "discord", "branch": "true"},
    {"source": "check", "target": "telegram", "branch": "true"}
  ]
}
```

| Field | Rule |
|---|---|
| `name` | required, 1 to 50 characters, spaces around are removed |
| `enable` | optional: left as it is when missing |
| `action` | optional, the trigger of the workflow: **missing** keeps the current one, **`null`** removes it, an object `{"type", "params"}` replaces it. `type` is a key listed in `GET /actions`. The first run is scheduled when it is saved; saving the same action again changes nothing |
| `nodes` | required, at most 50. With `edges`, they **replace all the previous ones** (send the whole graph, `[]` removes them all) |
| `nodes[].id` | chosen by the client, unique in the workflow, kept across saves: 1 to 64 letters, digits, `_` or `-`. `trigger` is reserved |
| `nodes[].type` | a REAction key listed in `GET /reactions` |
| `nodes[].params` | the JSON of that REAction. `{{...}}` placeholders are accepted, they are filled when the workflow runs |
| `edges` | required, at most 50: the links between the nodes |
| `edges[].source` | the id of a node, or `"trigger"` for the action |
| `edges[].target` | the id of a node |
| `edges[].branch` | optional, `out` by default: the output of the source the edge leaves from, one of its `branches` in `GET /reactions` (`true` for `logic.if`) |

The graph must be a **tree that starts at the trigger**: every node has exactly one parent (the
trigger or another node), so no loop and no node left alone. Several nodes can hang from the
same branch: they all run. Send the whole graph every time, not only what changed. A workflow
without an action is never triggered.

#### Answers

| Answer | When |
|---|---|
| `200` | the saved workflow: `id`, `name`, `enable`, `created_at`, `updated_at`, `action` (`null` if none), `nodes` and `edges` |
| `404` | the workflow does not exist **or belongs to someone else** |
| `422` | wrong shape, an unknown / invalid action or REAction, or a graph that is not a tree (see below). Nothing has changed |
| `401` | not logged in |

For a wrong action, node or edge, `detail[0].loc` tells which one and `detail[0].msg` why. Only
the first error is reported, the action first:

```json
{"detail": [{"loc": ["body", "action"], "msg": "minutes.minutes: Input should be greater than or equal to 1"}]}
{"detail": [{"loc": ["body", "nodes", 1], "msg": "unknown reaction: nope.x"}]}
{"detail": [{"loc": ["body", "edges", 2], "msg": "b already has a parent"}]}
```

A `timer.once` whose date is already past is refused (`"this action would never run: its date is past"`).
Everything is saved in one transaction: either the whole update is applied, or nothing.

#### How to use it

1. **Log in** and keep the token (see [Authentication](#authentication)). Every request below sends
   `Authorization: Bearer <token>`. In Postman, put it in the **Authorization** tab, not in the body.
2. **Find the keys and the JSON to send.** `GET /actions` and `GET /reactions` list every `type`
   with its `params_schema`; `GET /about.json` gives the same grouped by service.
3. **Create the workflow**, then keep its `id`:

   ```bash
   curl -X POST http://localhost:8000/workflows/ -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{"name": "Morning"}'
   ```

4. **Save its content:**

   ```bash
   curl -X PUT http://localhost:8000/workflows/1 -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{
       "name": "Morning",
       "action": {"type": "timer.every", "params": {"type": "minutes", "minutes": 5}},
       "nodes": [
         {"id": "n1", "type": "discord.post_message", "params": {"content": "Hello {{previous_node}}"}}
       ],
       "edges": [{"source": "trigger", "target": "n1"}]
     }'
   ```

5. **Change it later** by sending the whole body again. What you can do with `action`:

   | You want | Send |
   |---|---|
   | change only the nodes, keep the trigger | no `action` field |
| change only the name or the switch | `PATCH` instead of `PUT` |
   | change the trigger | `"action": {"type": "timer.once", "params": {"type": "in", "minutes": 10}}` |
   | remove the trigger (the workflow stops running) | `"action": null` |

The Timer `params` (`type` `minutes`, `day`, `week`, `month`, `at` or `in`) are listed in
[docs/SERVICES.md](../docs/SERVICES.md#22-timer-actions). To use the output of the previous node in a
REAction, see [Placeholders in `params`](../docs/backend/ADD_AND_RUN_REACTIONS.md#placeholders-in-params).

The route is in the `workflow_editor` module (`app/modules/workflow_editor/`), which calls the
`workflows` and `hooks` modules ([ADR-0012](../docs/adr/0012-save-a-workflow-with-its-action-and-reactions.md)).
