# [Spike][Persistence] Persistence selection — Decision

> This spike settles **the persistence stack** (database engine + access layer and the tooling around them) and ends with **a decision**, not production code. The POC is limited to **2 hours** per candidate.
> Each evaluated technology has its own sheet, made from [TEMPLATE.md](TEMPLATE.md), in `spikes/persistence/<technology>/SPIKE.md`.
> This document feeds the Milestone 1 deliverable: the persistence *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).

---
---

## 1. Question

**Which database and access layer should we use to store AREA's data?**

**Answer: PostgreSQL 17, accessed from FastAPI through SQLAlchemy 2 (async, `asyncpg`) with Alembic migrations.**

---

## 2. POC objectives

Every candidate implements the **same three things**, so the comparison is fair:

| # | Objective                    | What it must do                                                                                              |
| - | ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 1 | **Run + schema**             | The database runs in Docker Compose; a schema (or script) creates `users` (email, sign-up date) and `workflows` (name, owner). |
| 2 | **Add a user**               | Insert a user and an empty workflow linked to them from the CLI or a script, then read both back.            |
| 3 | **Delete a user**            | Delete the user and observe what happens to their workflow (deleted, delete refused, or left orphaned).      |

Optional, if time remains: add a field (e.g. `email_confirmed`) to the populated `users` without losing data.

Out of the POC: back-end integration, ORM / driver, migration tooling, OAuth2 tokens, encryption at rest, backups.

---

## 3. Context

### 3.1 Specifications requirements that constrain persistence

> Source: `docs/specifications/area-project.pdf`. Check the ones the choice must specifically address.

- [x] **Local accounts**: username / password with account confirmation (hashed passwords, confirmation tokens with expiry).
- [x] **External identities**: sign-in through an **OIDC** provider; *how external identities are linked to local users* is part of the data design and **must be documented**.
- [x] **Delegated access**: stored **OAuth 2.0** credentials per user and per service for unattended hooks; *their lifecycle* (refresh, expiry, revocation) **must be documented**.
- [x] **Workflows**: trigger, optional condition with 2 non-merging branches, reactions with their own parameters; the model **must not encode four reactions as a structural maximum**; validity checked on save.
- [x] **Data between nodes**: each node type declares the keys it publishes (`{{ trigger.subject }}`, `{{ node_2.file_id }}`); references outside the declaration are rejected on save.
- [x] **Autonomous hooks**: hooks must **not treat the same occurrence as a new event indefinitely**; how events are identified, scheduled and **persisted** is a decision to document and defend.
- [x] **Monitoring from mobile**: workflows can be enabled / disabled, and clients show **what they did** (execution history).
- [x] **Service discovery**: Services, Actions and REActions catalogue (ids, descriptions, parameters), documented and **versionable**, stored in code or in the database.
- [x] **Docker Compose**: the database runs as a service with a persistent volume; the schema is created reproducibly.
- [x] **CI / tests**: tests run against a real (or equivalent) database without manual steps, on success and failure paths.
- [x] **Documentation**: the persistence model and important data structures are documented, and the choice is defended at the final review.

### 3.2 Selected additional features that affect persistence

> Keep only the ones selected by the group.

- [ ] SYS-HEALTH: health checks (database reachable)
- [ ] ENG-ASYNC: asynchronous execution (async driver, job state)
- [ ] ENG-RETRY: retries and idempotency (unique keys, deduplication of triggers)
- [ ] ENG-EXT: extensible connectors (per-service parameters without schema change)
- [ ] ENG-TEMPLATES: shareable templates (workflows owned by one user, copied by others)
- [ ] ENG-ADMIN: administration area (roles, cross-user queries)
- [ ] SEC-AUTH: authentication hardening (lockout counters, sessions / refresh tokens)
- [ ] SEC-CRYPTO: encryption at rest (OAuth tokens, secrets)
- [ ] SEC-GDPR: personal data compliance (export, deletion, retention of execution history)
- [ ] SEC-DEPS: dependency scanning
- [ ] SYS-BACKUP: backup and restore (dump / restore tooling of the engine)
- [ ] SYS-SECRETS: secrets management (database credentials, encryption keys)
- [ ] SYS-OBS: observability (slow queries, metrics)
- [ ] Other: ...

### 3.3 Team

- **Technologies already known:** Python / FastAPI (back-end spike), SQL basics. PostgreSQL is known by name by the whole team but nobody has used it in a project. Nobody has used MongoDB or Pinecone.
- **What we don't know:** SQLAlchemy 2 async and Alembic in practice, how to encrypt OAuth tokens cleanly at the application level, and how to run the database in CI.

---

## 4. Layers and evaluation level

> - **POC**: database engine, evaluated with the three objectives of §2. One sheet per candidate.
> - **Docs**: secondary layers, compared from documentation.
> - **Default**: tooling, default choice without comparison, simply justified.

| Layer                          | Candidates (suggested)                                         | Level      | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | -------------------------------------------------------------- | ---------- | ------ | -------- | ---------------- | ------------------ |
| Database engine                | PostgreSQL, MongoDB, Pinecone                                  | POC        | [PostgreSQL](postgreSQL/SPIKE.md), [MongoDB](mongodb/SPIKE.md), [Pinecone](pinecone/SPIKE.md) | **PostgreSQL 17** | Highest score (§5.2): all three objectives done easily, the database enforces unique emails, valid owners and cascade deletes, and `JSONB` covers per-node parameters. | MongoDB: no foreign keys or cascade (orphaned workflows in the POC), no migration tool, encryption at rest Enterprise-only. Pinecone: vector store, cloud-only, no tables, relations or transactions; all three objectives blocked. |
| Access layer (ORM / driver)    | SQLAlchemy, Django ORM, SQLModel, raw driver                   | Docs       | -      | **SQLAlchemy 2 (async)** | Python standard ORM, async support with FastAPI, parameterized queries by default, Alembic built on it. | Django ORM needs Django (back-end is FastAPI); SQLModel is a thin layer over SQLAlchemy with less control; a raw driver means hand-written SQL and more injection risk. |
| Migrations                     | Alembic, hand-written SQL scripts                              | Docs       | -      | **Alembic** | Generates and versions migrations from SQLAlchemy models; replaces the POC `init/` scripts, which only run on an empty volume. | Hand-written scripts have no versioning or downgrade. |
| Async driver / pooling         | asyncpg, psycopg 3                                             | Docs       | -      | **asyncpg** (SQLAlchemy pool) | Fastest async PostgreSQL driver, supported by SQLAlchemy, pooling handled by the engine. | psycopg 3 is a valid fallback (sync + async) if asyncpg causes trouble. |
| Encryption at rest (secrets)   | App-level (Fernet, libsodium), DB extension (pgcrypto), none   | Docs       | -      | **App-level Fernet** (`cryptography`) for OAuth tokens; **Argon2** (pwdlib) for passwords | The key stays out of the database, so a dump or a leaked backup does not expose tokens. | pgcrypto sends the key to the database in each query (visible in logs); none is not acceptable for OAuth tokens. |
| Cache / queue store            | Redis, Valkey, database table, none                            | Docs       | -      | **None (PostgreSQL tables)** | `seen_events` with `ON CONFLICT DO NOTHING` deduplicates hook events; `SELECT ... FOR UPDATE SKIP LOCKED` is enough as a job queue at our scale. | Redis adds a service to run and secure; to reconsider if the background-job choice (back-end spike) needs it. |
| Backup / restore               | `pg_dump` + cron, managed tool, none                           | Docs       | -      | **`pg_dump` / `pg_restore`** | Built into the image, one command to dump and restore. | A managed tool is out of scope for a self-hosted Compose stack. |
| Test database                  | Testcontainers, Compose service in CI, in-memory SQLite        | Default    | -      | **PostgreSQL service in CI** (same image) | Tests run against the real engine with no manual step. | SQLite differs (no `JSONB`, different constraints), so tests would not prove much. |
| Admin / inspection tool        | psql, Adminer, pgAdmin                                         | Default    | -      | **psql** | Already in the image, used in the POC. | - |
| Dependency scanning            | pip-audit, Dependabot, OSV-Scanner                             | Default    | -      | **pip-audit + Dependabot** | Same as the back-end spike: covers SQLAlchemy, asyncpg and Alembic. | - |
| Docker image + volume          | Official image, named volume                                   | Default    | -      | **`postgres:17-alpine`** + named volume `pgdata` | Used in the POC with a `pg_isready` healthcheck; credentials from `.env`. | - |

---

## 5. Comparison

### 5.1 Criteria weights

> The specifications require relevant criteria **including security**. Weights from 1 to 3, used in the sheets.

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        | 2       |
| Fit with the data model         | 3       |
| Migrations / schema evolution   | 3       |
| Integration with the back-end   | 3       |
| Concurrency / async access      | 2       |
| Team familiarity                | 1       |

### 5.2 Grid

> Copy the scores from the sheets × weights.

**Layer: Database engine**

| Criterion (weight)                  | PostgreSQL | MongoDB | Pinecone |
| ----------------------------------- | ---------- | ------- | -------- |
| Security (2)                        | 4 × 2 = 8  | 3 × 2 = 6  | 3 × 2 = 6 |
| Fit with the data model (3)         | 5 × 3 = 15 | 4 × 3 = 12 | 1 × 3 = 3 |
| Migrations / schema evolution (3)   | 4 × 3 = 12 | 2 × 3 = 6  | 1 × 3 = 3 |
| Integration with the back-end (3)   | 5 × 3 = 15 | 4 × 3 = 12 | 3 × 3 = 9 |
| Concurrency / async access (2)      | 5 × 2 = 10 | 4 × 2 = 8  | 2 × 2 = 4 |
| Team familiarity (1)                | 2 × 1 = 2  | 2 × 1 = 2  | 1 × 1 = 1 |
| **Total (/ 70)**                    | **62**     | **46**     | **26**    |

Unweighted criteria from the sheets (for information):

| Criterion                       | PostgreSQL | MongoDB | Pinecone |
| ------------------------------- | ---------- | ------- | -------- |
| Docker setup                    | 5          | 4       | 1        |
| Tests / CI tooling              | 4          | 4       | 3        |
| Maturity / community / docs     | 5          | 3       | 4        |

POC objectives (§2):

| Objective         | PostgreSQL | MongoDB  | Pinecone |
| ----------------- | ---------- | -------- | -------- |
| 1. Run + schema   | OK         | Blocking | Blocking |
| 2. Add a user     | OK         | Blocking | Blocking |
| 3. Delete a user  | OK (cascade, no orphan) | OK (orphan left) | Blocking |
| Optional: add a field | OK (`ALTER TABLE ... DEFAULT false`) | Not done | - |

---

## 6. Acceptance criteria

- [x] Every candidate implements the three objectives of §2 (run + schema, add a user, delete a user) — all attempted; MongoDB and Pinecone hit blocking points, documented in their sheets
- [x] Every layer in §4 has a selected technology (or "none", justified)
- [x] One sheet per POC candidate and a filled grid (§5.2)
- [x] Security is one of the criteria in every sheet
- [x] Storage of passwords and OAuth tokens, identity linking and credential lifecycle are decided and justified (§8.1)
- [x] The way hooks persist already-seen events (deduplication) is decided (§8.1)
- [x] Remaining risks and unknowns are liste

---

## 7. Log

> Write as you go, **including dead ends** (material for the post-mortem).

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
| 2026-11-28, 1h | Pinecone: Python SDK quickstart, try to store users and workflows | Dead end: cloud-only (local image is a non-persistent emulator), every record must be a vector, no relations. Only useful as a secondary store for AI features. |
| 2026-11-29, 1h15 | PostgreSQL: Compose with `postgres:17-alpine`, `init/01-schema.sql`, `demo.sql` through `psql` | All objectives OK. Duplicate email and unknown owner rejected by constraints; `ON DELETE CASCADE` leaves no orphan; `ALTER TABLE` adds a column without data loss. Dead end: `init/` scripts only run on an empty volume (`down -v` needed). |
| 2026-11-30, 2h | MongoDB: Compose with `mongodb-atlas-local`, embedded documents | Schema and linked insert blocked; deleting a user leaves its workflows orphaned (no cascade). |

---

## 8. Results

### 8.1 Summary (3-5 lines)

We choose **PostgreSQL 17** (62/70 against 46 for MongoDB and 26 for Pinecone). AREA's data is mostly relational (users → identities, service tokens, workflows → nodes, executions), and PostgreSQL enforces those links itself: unique emails, valid owners and cascade deletes were all proven in the POC. Per-node parameters, which vary by node type, go in a `JSONB` column, and nodes are rows in a `nodes` table, so there is no maximum number of reactions. Hooks deduplicate events with a `seen_events` table (`UNIQUE (workflow_id, external_id)` + `INSERT ... ON CONFLICT DO NOTHING`). Identities use `UNIQUE (provider, subject)`, OAuth tokens use `UNIQUE (user_id, service)` and are encrypted by the back-end (Fernet) before storage, updated on refresh and deleted on revocation; passwords are hashed with Argon2.

### 8.2 Selected stack

| Layer | Technology | Version |
| ----- | ---------- | ------- |
| Database engine | PostgreSQL (`postgres:17-alpine`) | 17 |
| Access layer | SQLAlchemy (async) | 2.x |
| Migrations | Alembic | 1.x |
| Async driver | asyncpg | latest stable |
| Token encryption / password hashing | `cryptography` (Fernet) / pwdlib (Argon2) | latest stable |
| Queue / deduplication | PostgreSQL tables (`ON CONFLICT`, `SKIP LOCKED`) | - |
| Backup | `pg_dump` / `pg_restore` | 17 |
| Test database | PostgreSQL service in CI | 17 |
| Dependency scanning | pip-audit + Dependabot | - |

### 8.3 Remaining risks and unknowns

- Only objectives 1-3 were tested; the data model for nodes, identities, tokens and hook events comes from the docs and must be checked when writing the real schema.
- Workflow rules (one trigger, at most one condition, declared keys between nodes) are only partly enforceable in SQL; the rest is checked by the back-end on save and must be tested.
- Nobody in the team has used SQLAlchemy 2 async or Alembic: expect a learning curve.
- Fernet key management (where the key lives, how to rotate it) is not decided yet (see SYS-SECRETS).
- If the background-job choice of the back-end spike needs a broker (e.g. ARQ needs Redis), the "no cache / queue store" choice must be revisited.
- POC credentials are weak (`area` / `area`) and the port is published on `127.0.0.1`; production must use a strong password, a least-privilege app user and no published port.

### 8.4 Decision

**PostgreSQL 17 + SQLAlchemy 2 (async, asyncpg) + Alembic.**

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.5 Next steps

- [ ] Write / update the persistence technology selection document (Milestone 1)
- [ ] Add the database service to Docker Compose (image, volume, credentials through env vars)
- [ ] Write the initial schema and first migration (users, identities, service tokens, workflows, nodes, seen events, executions)
- [ ] Document the persistence model and important data structures (required by the specifications)
- [ ] Create the implementation tickets
- [ ] Delete or archive the POC code

---

## Reminders

- **2-hour POC per candidate, no more.**
- **No gold-plating**: the POC is throwaway, the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live.
