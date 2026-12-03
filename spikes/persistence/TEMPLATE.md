# <Technology> — Persistence spike

> Recap sheet for **one** storage technology evaluated during the persistence spike.
> Copy this file to `spikes/persistence/<technology>/SPIKE.md` (e.g. `postgresql/SPIKE.md`), next to the POC code, one sheet per candidate.
> The comparison and final choice are made in [DECISION.md](DECISION.md).

---

## Identity

| Field               | Value                                             |
| ------------------- | ------------------------------------------------- |
| Technology          | (e.g. PostgreSQL, MongoDB, SQLite…)               |
| POC tooling         | (e.g. `psql`, `mongosh`, `sqlite3`, Python script…) |
| Evaluated by        | @...                                              |
| Date                | `YYYY-MM-DD`                                      |
| Time spent          | 2h                                                |

---

## Overview

> What it is (database type: relational, document, embedded…), and why we are considering it for AREA.

...

---

## POC objectives

> The three objectives defined in [DECISION.md](DECISION.md#2-poc-objectives).
> Result: keep only one word among **OK** (done easily), **With effort** (done, but required extra work) or **Blocking** (could not be done).

### 1. Run + schema

- **Goal:** the database runs in Docker Compose; a schema (or script) creates `users` (email, sign-up date) and `workflows` (name, owner).
- **How it was done:** (image used, env vars / credentials, persistent volume, SQL file / validation rules / script…)
- **Result:** OK / With effort / Blocking

### 2. Add a user

- **Goal:** insert a user and an empty workflow linked to them from the CLI or a script, then read both back.
- **How it was done:** (foreign key / reference / embedded document, default sign-up date, unique email, query used…)
- **Result:** OK / With effort / Blocking

### 3. Delete a user

- **Goal:** delete the user and observe what happens to their workflow.
- **How it was done:** (cascade, delete refused, orphan left behind, manual clean-up needed…)
- **Result:** OK / With effort / Blocking

> Optional: add a field (e.g. `email_confirmed`) to the populated `users` without losing data. How: ...

---

## Fit with the specifications

> Remove the points that do not apply. Same result scale as above.

### 1. Data model (workflows and nodes)

- **Specifications:** workflows of trigger, optional condition (2 branches) and reactions, with no structural maximum; each node has its own parameters and declares the keys it publishes.
- **Question:** can we model fixed relations *and* variable per-node parameters / declared keys (e.g. JSON columns, documents) cleanly?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 2. Identities and delegated credentials

- **Specifications:** local passwords, OIDC identities linked to local users, OAuth2 tokens per user and service, with a documented lifecycle.
- **Question:** how do we store and link them safely (hashing, encryption at rest, unique constraints, refresh / revocation updates)?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 3. Hooks and execution history

- **Specifications:** hooks run autonomously, must not treat the same occurrence as a new event indefinitely, and clients show what workflows did.
- **Question:** can we deduplicate events (unique keys, atomic upserts), record executions, and handle concurrent / async access while the API runs?
- **Answer:** ...  **Result:** OK / With effort / Blocking

---

## Security

> Mandatory (criterion explicitly required by the specifications).

- Injection protection by default (parameterized queries, ORM escaping):
- Secrets at rest (password hashing, token encryption, DB credentials out of the repo):
- Known vulnerabilities (CVE, `pip-audit` / `npm audit` on the driver / ORM), patch responsiveness:
- Access control (dedicated DB user with minimal rights, no default credentials, port not exposed):

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](DECISION.md).

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        |       |         |
| Fit with the data model         |       |         |
| Migrations / schema evolution   |       |         |
| Integration with the back-end   |       |         |
| Concurrency / async access      |       |         |
| Team familiarity                |       |         |
| Docker setup                    |       |         |
| Tests / CI tooling              |       |         |
| Maturity / community / docs     |       |         |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
|           |            |

---

## POC

- **Code:** `spikes/persistence/<technology>/`
- **How to run:**
- **Dead ends encountered:**
