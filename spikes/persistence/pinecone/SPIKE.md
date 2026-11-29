# Pinecone — Persistence spike

> Recap sheet for **one** storage technology evaluated during the persistence spike.
> Copy this file to `spikes/persistence/<technology>/SPIKE.md` (e.g. `postgresql/SPIKE.md`), next to the POC code, one sheet per candidate.
> The comparison and final choice are made in [DECISION.md](DECISION.md).

---

## Identity

| Field               | Value                                             |
| ------------------- | ------------------------------------------------- |
| Technology          | Pinecone (managed vector database)                |
| POC tooling         | Pinecone console + Python SDK                     |
| Evaluated by        | Juliette Sistovaris                               |
| Date                | `2026-11-28`                                      |
| Time spent          | 1h                                                |

---

## Overview

Pinecone is a fully managed vector database for AI applications that enables fast storage, indexing and search of high-dimensional embeddings, supporting semantic search and recommendations without managing infrastructure.

- Stores and indexes vector embeddings efficiently.
- Enables fast similarity search for semantic matching.
- Supports applications like recommendations and search systems.
- Handles scaling and performance automatically.
- Provides filtering and real-time updates for dynamic data.

---

## POC objectives

> The three objectives defined in [DECISION.md](DECISION.md#2-poc-objectives).
> Result: keep only one word among **OK** (done easily), **With effort** (done, but required extra work) or **Blocking** (could not be done).

### 1. Run + schema

- **Goal:** the database runs in Docker Compose; a schema (or script) creates `users` (email, sign-up date) and `workflows` (name, owner).
- **How it was done:** Not reached. Pinecone is cloud-only; the Docker image an emulator for tests, data is lost when it stops. No tables or schema only indexes.
- **Result:** Blocking

### 2. Add a user

- **Goal:** insert a user and an empty workflow linked to them from the CLI or a script, then read both back.
- **How it was done:** No CLI. Every record must be a vector, or text embedded by an integrated-embedding index, so a user has no natural place.
- **Result:** Blocking

### 3. Delete a user

- **Goal:** delete the user and observe what happens to their workflow.
- **How it was done:** Same problem as insertion. No relations, so no cascade: deleting a user would leave its workflows orphaned unless deleted by hand.
- **Result:** Blocking

---

## Fit with the specifications

> Remove the points that do not apply. Same result scale as above.

### 1. Data model (workflows and nodes)

- **Specifications:** workflows of trigger, optional condition (2 branches) and reactions, with no structural maximum; each node has its own parameters and declares the keys it publishes.
- **Question:** can we model fixed relations *and* variable per-node parameters / declared keys (e.g. JSON columns, documents) cleanly?
- **Answer:** No. No relations or joins, metadata is flat (strings, numbers, booleans, string lists), max 40 KB per record.
- **Result:** Blocking

### 2. Identities and delegated credentials

- **Specifications:** local passwords, OIDC identities linked to local users, OAuth2 tokens per user and service, with a documented lifecycle.
- **Question:** how do we store and link them safely (hashing, encryption at rest, unique constraints, refresh / revocation updates)?
- **Answer:** Not designed for it: no unique constraint except the record id, no transactions, secrets would sit in plain metadata on a third-party cloud.
- **Result:** Blocking

### 3. Hooks and execution history

- **Specifications:** hooks run autonomously, must not treat the same occurrence as a new event indefinitely, and clients show what workflows did.
- **Question:** can we deduplicate events (unique keys, atomic upserts), record executions, and handle concurrent / async access while the API runs?
- **Answer:** Upsert by id could deduplicate events, but writes are indexed asynchronously (a record is not readable right away), with no transactions and no sorting for a history.
- **Result:** Blocking

---

## Security

> Mandatory (criterion explicitly required by the specifications).

- Injection protection by default (parameterized queries, ORM escaping): no query language; filters are JSON objects, so no injection in the SQL sense.
- Secrets at rest (password hashing, token encryption, DB credentials out of the repo): data encrypted at rest (AES-256) and in transit; access by API key, to keep out of the repo. No hashing or field encryption provided.
- Known vulnerabilities (CVE, `pip-audit` / `npm audit` on the driver / ORM), patch responsiveness: server patched by Pinecone (SaaS); only the SDK to scan with `pip-audit` / `npm audit`.
- Access control (dedicated DB user with minimal rights, no default credentials, port not exposed): API key roles (RBAC) per project. Pinecone Local ignores API keys. Data hosted outside our infrastructure (GDPR concern).

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](DECISION.md).

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 3     | Encryption and RBAC built in, but data on a third-party cloud |
| Fit with the data model         | 1     | No relations, flat metadata only |
| Migrations / schema evolution   | 1     | No schema, no migration tooling |
| Integration with the back-end   | 3     | Official Python and JS SDKs |
| Concurrency / async access      | 2     | Eventual consistency, no transactions, rate limits |
| Team familiarity                | 1     | Nobody has used it |
| Docker setup                    | 1     | Cloud-only, local image is an emulator |
| Tests / CI tooling              | 3     | Pinecone Local usable in CI |
| Maturity / community / docs     | 4     | Mature product, clear docs |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Fast semantic search on text | Not a general-purpose database: no tables, relations or transactions |
| Fully managed, embeds text for you | Cannot run self-hosted in Docker Compose with persistent data |
| Encryption at rest and RBAC built in | Needs an account, API key and internet: data leaves our infrastructure |

---

## POC

- **Code:** `spikes/persistence/pinecone/pinecone_quickstart.py`
- **How to run:**
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python pinecone_quickstart.py
- **Dead ends encountered:** records require a vector or text to embed, so plain data does not fit. Pinecone could only be a secondary store for AI features not the main database.
