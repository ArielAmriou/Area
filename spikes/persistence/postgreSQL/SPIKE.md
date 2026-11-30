# PostgreSQL — Persistence spike

> Recap sheet for PostgreSQL, made from [TEMPLATE.md](../TEMPLATE.md).
> The comparison and final choice are made in [DECISION.md](../DECISION.md).

---

## Identity

| Field               | Value                                             |
| ------------------- | ------------------------------------------------- |
| Technology          | PostgreSQL 17 (official `postgres:17-alpine` image) |
| POC tooling         | Docker Compose + `psql`                           |
| Evaluated by        | Pierrick Simon                                              |
| Date                | `2026-11-29`                                      |
| Time spent          | 1h15                                                |

---

## Overview

PostgreSQL is an open-source **relational** database. Data lives in tables linked by foreign keys, and the database itself enforces the rules (unique values, required fields, links between tables) inside transactions. It also has a `JSONB` column type to store flexible JSON data next to normal columns.

We are considering it for AREA because our data is mostly relational (a user owns workflows, a workflow has nodes, a user has tokens for each service), while node parameters vary from one node type to another, which `JSONB` handles.

---

## POC objectives

### 1. Run + schema

- **Goal:** the database runs in Docker Compose; a schema (or script) creates `users` (email, sign-up date) and `workflows` (name, owner).
- **How it was done:** [docker-compose.yml](poc/docker-compose.yml) runs the official `postgres:17-alpine` image. Credentials come from a `.env` file that git ignores (an `.env.example` file is committed). Data is kept in a named volume (`pgdata`), and a `pg_isready` healthcheck tells when the database is ready. The schema is a plain SQL file, [init/01-schema.sql](poc/init/01-schema.sql), that the image runs automatically on the first start. It creates `users` (`id`, unique `email`, `created_at` defaulting to `now()`) and `workflows` (`id`, `name`, `owner_id` referencing `users`).
- **Result:** OK

### 2. Add a user

- **Goal:** insert a user and an empty workflow linked to them from the CLI or a script, then read both back.
- **How it was done:** with `psql` inside the container ([demo.sql](poc/demo.sql)): one `INSERT` for the user, which gets its sign-up date automatically, one `INSERT` for the workflow, and a `JOIN` to read both back. The database also rejects bad data by itself (checked):
  - a second user with the same email → `duplicate key value violates unique constraint "users_email_key"`;
  - a workflow for a user that does not exist → `violates foreign key constraint "workflows_owner_id_fkey"`.
- **Result:** OK

### 3. Delete a user

- **Goal:** delete the user and observe what happens to their workflow.
- **How it was done:** the foreign key is declared with `ON DELETE CASCADE`, so deleting the user also deletes their workflows. After the `DELETE`, `SELECT count(*) FROM workflows` returns `0`: no orphan is left. Changing the rule to `ON DELETE RESTRICT` would make the database refuse the delete instead.
- **Result:** OK

> Optional: add a field (e.g. `email_confirmed`) to the populated `users` without losing data. How: `ALTER TABLE users ADD COLUMN email_confirmed BOOLEAN NOT NULL DEFAULT false;` existing rows get `false` and keep their data. Done in [demo.sql](poc/demo.sql).

---

## Fit with the specifications

### 1. Data model (workflows and nodes)

- **Specifications:** workflows of trigger, optional condition (2 branches) and reactions, with no structural maximum; each node has its own parameters and declares the keys it publishes.
- **Question:** can we model fixed relations *and* variable per-node parameters / declared keys (e.g. JSON columns, documents) cleanly?
- **Answer (from the docs, not tested in the POC):** yes. A `nodes` table linked to `workflows` holds one row per node (type, position, branch), so there is no maximum number of reactions. Parameters that change by node type go in a `JSONB` column, which can be queried and indexed. The rules (one trigger per workflow, at most one condition) can be enforced partly in the database with constraints and partly in the back-end when the workflow is saved.
- **Result:** OK (from docs)

### 2. Identities and delegated credentials

- **Specifications:** local passwords, OIDC identities linked to local users, OAuth2 tokens per user and service, with a documented lifecycle.
- **Question:** how do we store and link them safely (hashing, encryption at rest, unique constraints, refresh / revocation updates)?
- **Answer (from the docs, not tested in the POC):** each one maps to a table with a foreign key to `users`: `identities` (provider, subject) with a `UNIQUE (provider, subject)` constraint, and `service_tokens` with a `UNIQUE (user_id, service)` constraint, updated on refresh and deleted on revocation. Passwords are hashed by the back-end (Argon2 / bcrypt) before being stored. OAuth tokens should be encrypted by the back-end before being stored; the `pgcrypto` extension is an alternative.
- **Result:** OK (from docs)

### 3. Hooks and execution history

- **Specifications:** hooks run autonomously, must not treat the same occurrence as a new event indefinitely, and clients show what workflows did.
- **Question:** can we deduplicate events (unique keys, atomic upserts), record executions, and handle concurrent / async access while the API runs?
- **Answer (from the docs, not tested in the POC):** yes. A `seen_events` table with a `UNIQUE (workflow_id, external_id)` constraint and `INSERT ... ON CONFLICT DO NOTHING` records an event only once, even when two workers see it at the same time. An `executions` table, sorted by date, gives the history shown to clients. PostgreSQL handles many connections at once with transactions, and has async Python drivers (`asyncpg`, `psycopg 3`) that fit FastAPI. `SELECT ... FOR UPDATE SKIP LOCKED` can even be used as a simple job queue.
- **Result:** OK (from docs)

---

## Security

- **Injection protection by default (parameterized queries, ORM escaping):** all PostgreSQL drivers and ORMs (SQLAlchemy, asyncpg, psycopg) support parameterized queries, which keeps user input out of the SQL code. The risk only comes back if we build SQL strings by hand.
- **Secrets at rest (password hashing, token encryption, DB credentials out of the repo):** the POC keeps the database credentials in `.env`, which git ignores, with only an `.env.example` committed. The database does not hash passwords or encrypt fields by itself; the back-end must do it (or use `pgcrypto`).
- **Known vulnerabilities (CVE, `pip-audit` / `npm audit` on the driver / ORM), patch responsiveness:** PostgreSQL has a security team and publishes minor releases with fixes every quarter. Each major version is supported for 5 years (17 until 2029). The driver and ORM are not chosen yet, so no `pip-audit` was run.
- **Access control (dedicated DB user with minimal rights, no default credentials, port not exposed):** the port is only open on `127.0.0.1`, not on the network. The POC uses a single user (`area`), which owns the database, with the weak password `area` from `.env.example`. For the real project: a strong password, a separate user with only the rights the back-end needs, and no exposed port (the back-end reaches the database through the Compose network).

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](../DECISION.md).

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 4     | Parameterized queries, roles, local-only port; hashing / encryption done by the back-end |
| Fit with the data model         | 5     | Relations + constraints + `JSONB` for node parameters |
| Migrations / schema evolution   | 4     | `ALTER TABLE` keeps data; needs a migration tool (Alembic) |
| Integration with the back-end   | 5     | SQLAlchemy, asyncpg, psycopg work with FastAPI |
| Concurrency / async access      | 5     | Transactions, `ON CONFLICT`, async drivers |
| Team familiarity                | 2      | Never use but  know by all the team member         |
| Docker setup                    | 5     | Official image, init scripts, volume, healthcheck |
| Tests / CI tooling              | 4     | Same image as a CI service or Testcontainers; not tried |
| Maturity / community / docs     | 5     | 30+ years, very complete docs |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| The database enforces the rules itself (unique email, valid owner, cascade delete) | The schema must be planned and changed through migrations |
| Relations and flexible `JSONB` data in the same database | Node rules (one trigger, one condition max) are partly checked in the back-end |
| Running it in Docker took a few lines: official image, init SQL, healthcheck | Needs a separate migration tool (e.g. Alembic) |
| `ON CONFLICT` makes event deduplication simple and safe | Hashing and token encryption are left to the back-end |
| Very mature, well documented, used everywhere | |

---

## POC

- **Code:** `spikes/persistence/postgreSQL/poc/`
- **How to run:** see [poc/README.md](poc/README.md). In short:

  ```sh
  cd spikes/persistence/postgreSQL/poc
  cp .env.example .env
  docker compose up -d --wait
  docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < demo.sql
  ```

  The output shows the `alice@example.com` row with its workflow, then `remaining_workflows = 0`, then the `users` table with the new `email_confirmed` column. Data survives `docker compose down` / `up`; `down -v` deletes it.
- **Dead ends encountered:** the scripts in `init/` only run when the data volume is empty, so after editing the schema you must run `docker compose down -v` before `up` again. In the real project, migrations replace these init scripts.
