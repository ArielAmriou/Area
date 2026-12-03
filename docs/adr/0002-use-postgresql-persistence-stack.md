# ADR-0002: Use PostgreSQL, SQLAlchemy and Alembic as the persistence stack

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Pierrick Simon, Juliette Sistovaris
- **Scope:** persistence

## Context and problem

AREA must store users and their identities, OAuth tokens for third-party services, workflows and their nodes, hook events and execution history. The specifications require:

- local accounts with hashed passwords, plus **OIDC identities linked to local users**;
- **OAuth 2.0 tokens** per user and per service, with a documented lifecycle (refresh, expiry, revocation);
- workflows with **no structural maximum on reactions**, and per-node parameters that vary by node type;
- hooks that **never treat the same event as new twice**;
- a database run by Docker Compose with a persistent volume, and tests against a real database in CI.

The back end is Python / FastAPI ([ADR-0001](0001-use-python-fastapi-backend-stack.md)). Nobody on the team has used PostgreSQL, MongoDB or Pinecone in a project.

## Decision drivers

Weighted criteria from the spike (weight 1-3):

- Fit with the data model (3)
- Migrations / schema evolution (3)
- Integration with the back end (3)
- Security (2)
- Concurrency / async access (2)
- Team familiarity (1)

## Considered options

Each candidate had the same 2-hour POC: run in Docker Compose with a `users` / `workflows` schema, add a user with a workflow, then delete the user.

### Option 1: PostgreSQL 17 (62 / 70)

- **Pros:** all three objectives done easily. The database itself enforces unique emails and valid owners, and its cascade deletes left no orphaned workflow. `JSONB` covers per-node parameters. `ALTER TABLE` added a column without data loss.
- **Cons:** `init/` scripts only run on an empty volume, so a real migration tool is needed.

### Option 2: MongoDB (46 / 70)

- **Pros:** flexible documents and a familiar JSON format.
- **Cons:** schema creation and the linked insert were blocked in the POC. There are no foreign keys or cascades, so deleting a user left orphaned workflows. No migration tool. Encryption at rest is Enterprise-only.

### Option 3: Pinecone (26 / 70)

- **Pros:** useful as a vector store for possible AI features.
- **Cons:** cloud-only (the local image is a non-persistent emulator). Every record must be a vector, with no tables, relations or transactions. All three objectives were blocked.

## Decision

We choose **PostgreSQL 17**, accessed from FastAPI through **SQLAlchemy 2 (async, asyncpg)**, with **Alembic** migrations. AREA's data is mostly relational, and PostgreSQL enforces those links itself, as the POC showed.

| Layer | Choice | Why |
| ----- | ------ | --- |
| Database engine | **PostgreSQL 17** (`postgres:17-alpine`, named volume `pgdata`) | Highest score; constraints and cascades proven in the POC. |
| Access layer | **SQLAlchemy 2 (async)** | Python standard ORM, async with FastAPI, parameterised queries by default. The Django ORM needs Django; SQLModel offers less control. |
| Migrations | **Alembic** | Versioned migrations from SQLAlchemy models, with downgrade support. Replaces the POC `init/` scripts. |
| Async driver | **asyncpg** (SQLAlchemy pool) | Fast async driver; psycopg 3 as a fallback. |
| Secrets at rest | **Fernet** (`cryptography`) for OAuth tokens, **Argon2** (pwdlib) for passwords | The key stays out of the database, so a dump does not expose tokens. pgcrypto would send the key in every query. |
| Queue / deduplication | **PostgreSQL tables**, no Redis | `seen_events` + `ON CONFLICT DO NOTHING` deduplicates hook events; `FOR UPDATE SKIP LOCKED` is enough as a job queue at our scale. |
| Backup | **`pg_dump` / `pg_restore`** | Built into the image. |
| Test database | **PostgreSQL service in CI** (same image) | SQLite differs (no `JSONB`, different constraints). |
| Dependency scanning | **pip-audit + Dependabot** | Same as the back end. |

Main data rules:

- identities: `UNIQUE (provider, subject)`;
- service tokens: `UNIQUE (user_id, service)`, encrypted before storage, updated on refresh and deleted on revocation;
- nodes are rows in a `nodes` table, so there is no fixed number of reactions, and per-node parameters go in `JSONB`;
- hook events: `UNIQUE (workflow_id, external_id)`.

## Consequences

### Positive

- Data integrity (unique emails, valid owners, no orphans, no duplicate events) is enforced by the database, not only by the code.
- One engine covers storage, deduplication and the job queue: one service to run and secure.
- Tests run against the same engine as production.

### Negative

- Only the three POC objectives were tested. The model for nodes, identities, tokens and hook events comes from the docs and must be checked when writing the real schema.
- Some workflow rules cannot be expressed in SQL: one trigger, at most one condition, and declared keys between nodes. The back end must check them on save and test them.
- Nobody on the team has used SQLAlchemy 2 async or Alembic, so expect a learning curve.
- Fernet key management (where the key lives, how it rotates) is not decided yet.
- The POC credentials are weak (`area` / `area`). Production needs a strong password, a least-privilege application user and no published port.

### Neutral

- If the background job choice needs a broker (for example ARQ with Redis), the "no Redis" choice must be revisited in a new ADR.
- `JSONB` keeps the per-node parameters flexible, but their structure is validated by the back end (Pydantic), not by the database.

## Links

- Evidence: [spikes/persistence/DECISION.md](../../spikes/persistence/DECISION.md), [PostgreSQL sheet](../../spikes/persistence/postgreSQL/SPIKE.md), [MongoDB sheet](../../spikes/persistence/mongodb/SPIKE.md), [Pinecone sheet](../../spikes/persistence/pinecone/SPIKE.md)
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md)
