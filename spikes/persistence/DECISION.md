# [Spike][Back] Persistence stack selection — Decision

> This spike settles **the persistence stack** (database engine + access layer and the tooling around them) and ends with **a decision**, not production code. The POC is limited to **2 hours** per candidate.
> Each evaluated technology has its own sheet, made from [TEMPLATE.md](TEMPLATE.md), in `spikes/persistence/<technology>/SPIKE.md`.
> The POC tests the **database engine alone**, through its command-line client or a small script, with no back-end. Access layers (ORM / driver) and migration tools are compared from documentation, in the language selected in `spikes/backend/DECISION.md`.
> This document feeds the Milestone 1 deliverable: the persistence *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).

---

## 0. Metadata

| Field            | Value                                               |
| ---------------- | --------------------------------------------------- |
| Owner            | @...                                                |
| POC timebox      | **2h** per candidate                                |
| Date             | `YYYY-MM-DD`, from `HH:MM` to `HH:MM`               |
| Status           | To do / In progress / Done (keep the right one)     |
| Issue / ticket   | #...                                                |

---

## 1. Question

**Which database and access layer should we use to store AREA's data?**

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

- [ ] **Local accounts**: username / password with account confirmation (hashed passwords, confirmation tokens with expiry).
- [ ] **External identities**: sign-in through an **OIDC** provider; *how external identities are linked to local users* is part of the data design and **must be documented**.
- [ ] **Delegated access**: stored **OAuth 2.0** credentials per user and per service for unattended hooks; *their lifecycle* (refresh, expiry, revocation) **must be documented**.
- [ ] **Workflows**: trigger, optional condition with 2 non-merging branches, reactions with their own parameters; the model **must not encode four reactions as a structural maximum**; validity checked on save.
- [ ] **Data between nodes**: each node type declares the keys it publishes (`{{ trigger.subject }}`, `{{ node_2.file_id }}`); references outside the declaration are rejected on save.
- [ ] **Autonomous hooks**: hooks must **not treat the same occurrence as a new event indefinitely**; how events are identified, scheduled and **persisted** is a decision to document and defend.
- [ ] **Monitoring from mobile**: workflows can be enabled / disabled, and clients show **what they did** (execution history).
- [ ] **Service discovery**: Services, Actions and REActions catalogue (ids, descriptions, parameters), documented and **versionable**, stored in code or in the database.
- [ ] **Docker Compose**: the database runs as a service with a persistent volume; the schema is created reproducibly.
- [ ] **CI / tests**: tests run against a real (or equivalent) database without manual steps, on success and failure paths.
- [ ] **Documentation**: the persistence model and important data structures are documented, and the choice is defended at the final review.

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

- **Technologies already known:** ...
- **What we don't know:** ...

---

## 4. Layers and evaluation level

> - **POC**: database engine, evaluated with the three objectives of §2. One sheet per candidate.
> - **Docs**: secondary layers, compared from documentation.
> - **Default**: tooling, default choice without comparison, simply justified.

| Layer                          | Candidates (suggested)                                         | Level      | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | -------------------------------------------------------------- | ---------- | ------ | -------- | ---------------- | ------------------ |
| Database engine                | PostgreSQL, MySQL / MariaDB, MongoDB, SQLite, ...              | POC        |        |          |                  |                    |
| Access layer (ORM / driver)    | SQLAlchemy, Django ORM, Prisma, TypeORM, Mongoose, GORM, raw driver | Docs  |        |          |                  |                    |
| Migrations                     | Alembic, Prisma Migrate, TypeORM migrations, golang-migrate    | Docs       |        |          |                  |                    |
| Async driver / pooling         | asyncpg, psycopg 3, pg / pg-pool, pgx                          | Docs       |        |          |                  |                    |
| Encryption at rest (secrets)   | App-level (Fernet, libsodium), DB extension (pgcrypto), none   | Docs       |        |          |                  |                    |
| Cache / queue store            | Redis, Valkey, database table, none                            | Docs       |        |          |                  |                    |
| Backup / restore               | `pg_dump` / `mongodump` + cron, managed tool, none             | Docs       |        |          |                  |                    |
| Test database                  | Testcontainers, Compose service in CI, in-memory SQLite        | Default    |        |          |                  |                    |
| Admin / inspection tool        | psql, Adminer, pgAdmin, MongoDB Compass                        | Default    |        |          |                  |                    |
| Dependency scanning            | pip-audit, npm audit, Dependabot, OSV-Scanner                  | Default    |        |          |                  |                    |
| Docker image + volume          | Official image (`postgres`, `mongo`…), named volume            | Default    |        |          |                  |                    |

---

## 5. Comparison

### 5.1 Criteria weights

> The specifications require relevant criteria **including security**. Weights from 1 to 3, used in the sheets.

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        |        |
| Fit with the data model         |        |
| Migrations / schema evolution   |        |
| Integration with the back-end   |        |
| Concurrency / async access      |        |
| Team familiarity                |        |

### 5.2 Grid

> Copy the scores from the sheets × weights.

**Layer: Database engine**

| Criterion (weight)              | Candidate A | Candidate B | Candidate C |
| ------------------------------- | ----------- | ----------- | ----------- |
| Security ( )                    |             |             |             |
| Fit with the data model ( )     |             |             |             |
| ...                             |             |             |             |
| **Total**                       |             |             |             |

---

## 6. Acceptance criteria

- [ ] Every candidate implements the three objectives of §2 (run + schema, add a user, delete a user)
- [ ] Every layer in §4 has a selected technology (or "none", justified)
- [ ] One sheet per POC candidate and a filled grid (§5.2)
- [ ] Security is one of the criteria in every sheet
- [ ] Storage of passwords and OAuth tokens, identity linking and credential lifecycle are decided and justified
- [ ] The way hooks persist already-seen events (deduplication) is decided
- [ ] Remaining risks and unknowns are listed
- [ ] Follow-up tickets are created and linked
- [ ] Results shared with the team (daily / meeting / PR of this file)

---

## 7. Log

> Write as you go, **including dead ends** (material for the post-mortem).

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
|      |                |                   |

---

## 8. Results

### 8.1 Summary (3-5 lines)

...

### 8.2 Selected stack

| Layer | Technology | Version |
| ----- | ---------- | ------- |
|       |            |         |

### 8.3 Remaining risks and unknowns

- ...

### 8.4 Decision

> **Approved by:** @... on `YYYY-MM-DD`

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
