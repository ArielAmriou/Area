# MongoDB — Persistence spike

> Recap sheet for **one** storage technology evaluated during the persistence spike.
> Copy this file to `spikes/persistence/<technology>/SPIKE.md` (e.g. `postgresql/SPIKE.md`), next to the POC code, one sheet per candidate.
> The comparison and final choice are made in [DECISION.md](DECISION.md).

---

## Identity

| Field               | Value                                             |
| ------------------- | ------------------------------------------------- |
| Technology          | MongoDB                                           |
| POC tooling         | MongoDB Community (`mongodb-atlas-local` image)   |
| Evaluated by        | Juliette Sistovaris                               |
| Date                | `2026-11-30`                                      |
| Time spent          | 2h                                                |

---

## Overview

MongoDB works as a NoSQL, document-oriented database that stores data in a flexible, JSON-like format called BSON (Binary JSON). Instead of rows and columns (like SQL), it uses collections and documents:

- Database: A container for collections (similar to schema in SQL).
- Collection: A group of documents (similar to a table).
- Document: A record stored in JSON-like key-value pairs

---

## POC objectives

> The three objectives defined in [DECISION.md](DECISION.md#2-poc-objectives).
> Result: keep only one word among **OK** (done easily), **With effort** (done, but required extra work) or **Blocking** (could not be done).

### 1. Run + schema

- **Goal:** the database runs in Docker Compose; a schema (or script) creates `users` (email, sign-up date) and `workflows` (name, owner).
- **How it was done:** a Docker compose file creates a container with the mongodb-atlas-local image, environment variables, persistent volume, and a schema file.
- **Result:** Blocking

### 2. Add a user

- **Goal:** insert a user and an empty workflow linked to them from the CLI or a script, then read both back.
- **How it was done:** embedded document
- **Result:** Blocking

### 3. Delete a user

- **Goal:** delete the user and observe what happens to their workflow.
- **How it was done:** orphan left behind
- **Result:** OK

> Optional: add a field (e.g. `email_confirmed`) to the populated `users` without losing data. How: not done. No schema change needed; existing documents lack the field until an `updateMany` sets it.

---

## Fit with the specifications

> Remove the points that do not apply. Same result scale as above.

### 1. Data model (workflows and nodes)

- **Specifications:** workflows of trigger, optional condition (2 branches) and reactions, with no structural maximum; each node has its own parameters and declares the keys it publishes.
- **Question:** can we model fixed relations *and* variable per-node parameters / declared keys (e.g. JSON columns, documents) cleanly?
- **Answer:** Yes for workflows: a document with an array of nodes and free-form parameters. Relations (user → workflows) are references with no foreign keys or cascade.
- **Result:** OK

### 2. Identities and delegated credentials

- **Specifications:** local passwords, OIDC identities linked to local users, OAuth2 tokens per user and service, with a documented lifecycle.
- **Question:** how do we store and link them safely (hashing, encryption at rest, unique constraints, refresh / revocation updates)?
- **Answer:** Unique indexes cover emails and provider IDs. Hashing is done in the app. Encryption at rest is Enterprise-only; in Community, tokens need client-side field encryption.
- **Result:** With effort

### 3. Hooks and execution history

- **Specifications:** hooks run autonomously, must not treat the same occurrence as a new event indefinitely, and clients show what workflows did.
- **Question:** can we deduplicate events (unique keys, atomic upserts), record executions, and handle concurrent / async access while the API runs?
- **Answer:** A unique index on (workflow, event ID) plus upsert deduplicates events. TTL indexes can expire old history. Transactions need a replica set (provided by the atlas-local image).
- **Result:** OK

---

## Security

> Mandatory (criterion explicitly required by the specifications).

- Injection protection by default (parameterized queries, ORM escaping): no SQL injection, but operator injection (`$ne`, `$gt`…) if raw user JSON reaches a query. Input must be validated.
- Secrets at rest (password hashing, token encryption, DB credentials out of the repo): no built-in hashing. Encryption at rest is Enterprise-only. Credentials go in environment variables.
- Known vulnerabilities (CVE, `pip-audit` / `npm audit` on the driver / ORM), patch responsiveness: MongoBleed (CVE-2025-14847, Dec. 2025) leaked memory without authentication. It was patched quickly; pin a fixed image version.
- Access control (dedicated DB user with minimal rights, no default credentials, port not exposed): authentication only if a root user is set. Create an app user with `readWrite` on one database. Do not publish port 27017.

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](DECISION.md).

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 3     | Solid access control, but encryption at rest is Enterprise-only and auth is off by default |
| Fit with the data model         | 4     | Great for workflows and nodes; weak for relations (no foreign keys or cascade) |
| Migrations / schema evolution   | 2     | Flexible schema, but no built-in migration tool |
| Integration with the back-end   | 4     | Official drivers (PyMongo with async, Node driver), plus Mongoose / Beanie |
| Concurrency / async access      | 4     | Atomic single-document writes; transactions with a replica set |
| Team familiarity                | 2     | To adjust to the team |
| Docker setup                    | 4     | Official images, volume and init scripts supported |
| Tests / CI tooling              | 4     | Testcontainers module, easy throwaway containers |
| Maturity / community / docs     | 5     | Very mature, large community, detailed docs |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Flexible documents fit workflows with variable nodes and parameters | No foreign keys or cascade: orphans must be cleaned by the app |
| Unique indexes, upserts and TTL indexes suit hooks and history | Encryption at rest is Enterprise-only |
| Official Docker images, mature drivers and docs | No built-in migration tool; schema drift is easy |

---

## POC

- **Code:** `spikes/persistence/mongodb/poc`
- **How to run:** `docker compose up -d`, then `mongosh` with the connection string from the environment variables.
- **Dead ends encountered:** deleting a user leaves its workflows orphaned; there is no cascade.
