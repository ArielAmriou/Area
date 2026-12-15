# AREA — Selected additional features

> This document lists **the additional features the group selected** from the catalogue, and what each of them requires.
> Sources: [`docs/specifications/area-project.pdf`](specifications/area-project.pdf) (feature catalogue and difficulty) and [`docs/specifications/area-additional_features.pdf`](specifications/area-additional_features.pdf) (detail of each feature).

## 1. Selected features

| # | Id               | Name                     | Difficulty | Customer need                                                                                          |
| - | ---------------- | ------------------------ | ---------- | ------------------------------------------------------------------------------------------------------ |
| 1 | **AI-NODE**      | Autonomous AI node       | 3          | *"Use a language model as a workflow capability without making the whole engine depend on one provider."* |
| 2 | **ENG-ASYNC**    | Asynchronous execution   | 3          | *"A slow partner must not hold the whole product hostage or lose work."*                               |
| 3 | **SYS-OBS**      | Observability            | 3          | *"I need to understand a workflow execution after it happened and see the product's behavior over time."* |
| 4 | **ENG-ADMIN**    | Administration area      | 2          | *"Support must administer the product without opening the database or stealing user credentials."*    |
| 5 | **SEC-CRYPTO**   | Encryption at rest       | 2          | *"Assume an attacker obtains the database. Limit what the dump reveals."*                              |
| 6 | **SYS-SECRETS**  | Secrets management       | 1          | *"Prove secrets do not leak through source, images or logs."*                                          |
| 7 | **SYS-HEALTH**   | Health checks            | 1          | *"Tell me which dependency is failing."*                                                               |
| 8 | **ENG-ADR**      | Architecture decision records | 1     | *"Leave the reasons behind important architecture choices, not a novel."*                              |

**D = 3 + 3 + 3 + 2 + 2 + 1 + 1 + 1 = 16.**

Domains: artificial intelligence (AI-NODE), software engineering (ENG-ASYNC, ENG-ADMIN, ENG-ADR), systems (SYS-OBS, SYS-SECRETS, SYS-HEALTH), security (SEC-CRYPTO).

---

## 2. Subject requirement

| Requirement (`M` = group members) | Our value | Valid for |
| --------------------------------- | --------- | --------- |
| `D ≥ 2 * M`                       | D = 16    | `M ≤ 8`   |

---

## 3. Revision of the selection at milestone 2

The subject lets a group revise its selection **once**, at the second milestone (MVP). After that it is frozen and evaluated at the final milestone. This is that revision.

| | Before (milestone 1) | After (milestone 2) |
| - | -------------------- | ------------------- |
| Kept | AI-NODE (3), ENG-ASYNC (3) | AI-NODE (3), ENG-ASYNC (3) |
| Dropped | AI-PROMPT (1), ENG-RETRY (2) | — |
| Added | — | SYS-OBS (3), ENG-ADMIN (2), SEC-CRYPTO (2), SYS-SECRETS (1), SYS-HEALTH (1), ENG-ADR (1) |
| **D** | **9** (3 + 1 + 3 + 2) | **16** (3 + 3 + 3 + 2 + 2 + 1 + 1 + 1) |

What the new features start from, in the code that exists today (the evidence is in [PROGRESS.md](PROGRESS.md)):

- **ENG-ADR**: 15 records are already committed in [`docs/adr/`](adr/README.md), with a template, statuses and dates.
- **SYS-HEALTH**: `GET /health` already exists and checks the database.
- **SYS-OBS**: the `workflows_archive` table (status, start and end) is already in the schema, ready to hold run records.
- **ENG-ADMIN**: the `is_superuser` role already protects `GET /users/` and `DELETE /users/{id}`.
- **SYS-SECRETS**: `.env.example` exists, and the CI starts the whole stack from a copy of it.

AI-PROMPT and ENG-RETRY are no longer part of the selection: their criteria are not evaluated and their sections were removed from this document. Reason for the change: the group dropped them because they no longer interest the group and no longer seem relevant to the product. The effort goes to features that build on what the product already has (workflow engine, hooks, authentication, health route, ADRs).

---

## 4. Features in detail

Each feature lists the acceptance criteria from the catalogue (what must be demonstrated) and how we plan to meet them. A checked box means the criterion can be observed today; see [PROGRESS.md](PROGRESS.md) for the evidence.

### 4.1 AI-NODE — Autonomous AI node (difficulty 3)

**Acceptance criteria**

- [ ] An AI node takes part in the ordinary workflow and key path mechanism.
- [ ] Model access sits behind an abstraction with a **real** implementation and a **deterministic** one; switching between them is configuration.
- [ ] Deterministic runs are reproducible with nothing leaving the machine: the evaluator runs the same workflow twice and compares.
- [ ] Cost is bounded by documented controls (quota, timeout, size limits), each demonstrated with what the user sees when it is reached.
- [ ] Repeated identical work is served without a second outbound call (cache).
- [ ] A dry run shows what would be requested without sending it.
- [ ] At least **two use cases** with declared input and output shapes and credible user stories.
- [ ] Published keys are declared per instance; a key path to an undeclared key is refused when the workflow is saved.

**Planned approach**

- A `ModelProvider` interface with two implementations: a real provider (chosen by configuration) and a deterministic fake that returns stable outputs without network access.
- Two use cases built on our services (see [SERVICES.md](SERVICES.md)):
  1. **Summarize an email**: input `{{ trigger.body }}` → output `summary` (text), e.g. sent to Telegram or Discord.
  2. **Classify an email**: input `{{ trigger.subject }}` + `{{ trigger.body }}` → output `category` (one of a declared list, e.g. `invoice`, `school`, `other`), used by a condition node.
- Controls: per-user quota, request timeout, maximum input size; a cache keyed on (prompt version, model, input) to avoid a second call.

### 4.2 ENG-ASYNC — Asynchronous execution (difficulty 3)

**Acceptance criteria**

- [ ] Workflow execution continues **outside the request** that triggered it; the request answers before the work is finished.
- [ ] An existing **broker or job queue** carries pending work, and the choice is justified.
- [ ] A **worker separate from the application server** can be stopped, work queued, then restarted **without losing that work**.
- [ ] Third-party waits are bounded by **documented timeouts**.
- [ ] Worker capacity can be changed through **configuration**, not source changes.

**Planned approach**

- Hooks and API calls enqueue a workflow run; one or more worker containers (Docker Compose service) consume the queue.
- The broker / job queue is **to be decided in a dedicated spike**, with the choice justified (durability when the worker is down is the key criterion).
- Every outbound HTTP call to a service (Gmail, GitHub, Discord, Telegram) has a documented timeout.
- Worker count and concurrency are environment variables.

### 4.3 SYS-OBS — Observability (difficulty 3)

**Acceptance criteria**

- [ ] Every workflow run writes a **persisted record**: AREA, user, timing, nodes run with their inputs and outputs, and outcome.
- [ ] Finished runs are **never rewritten**, and the enforcement is explained.
- [ ] Run count, failure rate and duration are exposed over HTTP in a **documented format that a monitoring tool of the market reads without adaptation**.
- [ ] A **provisioned dashboard** comes up with the stack, populated after a few runs, with no manual setup.
- [ ] From the **web client alone**, the evaluator learns how much the product ran over a period and which AREA fails most.
- [ ] The history, the metrics and the web views read **one single store** of execution records.

**Planned approach**

- Extend the existing `workflows_archive` table (`workflow_id`, `status`, `start_at`, `end_at`) into the run record: owner, and one row per node run with its input and output. `run_workflow` writes it; the history routes (issues on the workflow history) read it.
- A finished run is never updated: the repository exposes only "start a run", "add a node result" and "finish a run (once)", and the finish step refuses a run that already has an `end_at`. No update or delete route exists.
- Metrics in the Prometheus text format on a `/metrics` route, computed from the same table. Whether we use a library or write the text by hand, and which dashboard tool runs in Docker Compose, are **decisions still open**: a new dependency or image needs the team's approval (see `CLAUDE.md`).
- The web client gets a statistics view (runs per period, failure rate per AREA) from one history route.

### 4.4 ENG-ADMIN — Administration area (difficulty 2)

**Acceptance criteria**

- [x] An **administrator role** protects an administration area, and a normal user is refused.
- [ ] Administrators can **inspect and disable users and services**: a disabled user can no longer authenticate, and AREA depending on a disabled service stop triggering.
- [ ] Administrators can **inspect user AREA without learning third party tokens**.
- [ ] State-changing administrative actions are **audited** with actor and time.
- [ ] The administration area **links to execution records** rather than duplicating them when SYS-OBS is also selected.

**Planned approach**

- The role exists: `User.is_superuser` and the `CurrentSuperuser` dependency, which answers `403` to a normal user (tested in `backend/tests/test_users.py`). New admin routes use the same dependency.
- Disabling a user: `User.is_active` already makes the login and the token check refuse the account. What is missing is the admin route that sets it.
- Disabling a service: a flag per service, read by `schedule_due_hooks` so the hooks of a disabled service are skipped.
- Inspecting an AREA: the admin reads the workflow with its action and REActions (`WorkflowFull`); third party tokens are never part of that answer.
- Audit: an append-only table (actor, action, target, time), written in the same transaction as the change.
- Execution records: a link to the SYS-OBS history of the AREA, not a copy.

### 4.5 SEC-CRYPTO — Encryption at rest (difficulty 2)

**Acceptance criteria**

- [ ] The group shows what a **database dump exposed before encryption** and identifies the sensitive data.
- [ ] Third party tokens are **encrypted at rest with an authenticated cipher**, and the evaluator reads ciphertext in the database.
- [ ] The **key lives outside** the source, the repository and the database, and its provisioning is documented.
- [ ] **No token**, in clear or encrypted, appears in the logs of a full AREA run.
- [ ] **Key rotation** is documented, including what happens to data encrypted with the previous key.
- [ ] A **tampered token is detected and refused** when the evaluator alters one byte.

**Planned approach**

- Sensitive data today: password hashes (Argon2, already not reversible). Third party OAuth tokens will be the main target, so this feature starts when the first OAuth2 service (GitHub, Gmail or Discord) stores its tokens.
- An authenticated cipher (for example AES-GCM or Fernet), applied in one place before a token is written and after it is read. A flipped byte makes decryption fail, and the token is refused.
- The key comes from an environment variable documented in `.env.example` (never from the repository or the database). The ciphertext stores a key identifier so a rotation can re-encrypt old rows.
- The choice of library is **open**: it may be a new dependency, which needs the team's approval.

### 4.6 SYS-SECRETS — Secrets management (difficulty 1)

**Acceptance criteria**

- [ ] **Secret scanning** over current content and history is clean, or every historical secret is documented as revoked, with the proof.
- [ ] A complete **`.env.example`** documents every required variable with a description and a harmless placeholder.
- [ ] A **fresh clone** configured from the example file starts a running product, and the evaluator does it.
- [ ] Secrets reach containers through the **environment** or an orchestrator secret mechanism, never through committed files or baked images.
- [ ] **No secret appears in any service log**, and the evaluator greps a full run.

**Planned approach**

- `.env.example` is already the template; the CI job `build.yml` copies it to `.env` and starts the stack, which is the "fresh clone" check. Each new variable (Telegram bot token, GitHub OAuth client, encryption key) is added to it in the same pull request.
- Secrets reach containers through `docker-compose.yml` environment from `.env`, which is git-ignored.
- Secret scanning of the history needs a scanner. Which one is **open**: a new tool or CI action needs the team's approval.
- Log check: a documented command greps the logs of a full run for the known secret values.

### 4.7 SYS-HEALTH — Health checks (difficulty 1)

**Acceptance criteria**

- [ ] A machine readable HTTP health endpoint **reports each dependency separately**: at least the database, the third party authentication providers and whatever runs the hooks.
- [ ] A required dependency failure turns the answer into a **failing status**.
- [ ] The evaluator **stops the database container** and sees it identified.
- [ ] Checks are **bounded**, so the endpoint answers within one second even when a dependency is unreachable.
- [ ] **No secret, connection string or stack trace** is exposed.

**Planned approach**

- `GET /health` exists (`backend/app/modules/health/router.py`): it runs `SELECT 1` and answers `503` with `{"status": "error", "database": "unreachable"}` when it fails. No secret is returned.
- To add: a `hooks` entry (scheduler running, workers alive), an entry per third party authentication provider once OIDC is in place, and a one-second time limit on each check.

### 4.8 ENG-ADR — Architecture decision records (difficulty 1)

**Acceptance criteria**

- [ ] At least **three significant ADRs** are committed, one of them about the workflow engine, each saying why it deserved a record.
- [x] Each gives **context, real alternatives, decision and accepted consequences**.
- [ ] Rejected alternatives are rejected **for this project**, not declared universally bad.
- [ ] Records are **dated and carry a status**, and superseded decisions point to their replacement.
- [ ] Any group member can say **what the product would look like under a rejected option** the evaluator picks.

**Planned approach**

- 15 ADRs (0000 to 0014) are in [`docs/adr/`](adr/README.md), from a common template with status and date. The workflow engine is covered by ADR-0010 (registry), ADR-0011 (data between nodes), ADR-0012 (saving a workflow) and ADR-0014 (condition node).
- To do before the final milestone: move the ADRs still `Proposed` to `Accepted` once reviewed, check that each one states why it deserved a record and that its rejected options are judged for this project, and write a new ADR for each decision still open (ENG-ASYNC broker, metrics format, token encryption, secret scanner). A new ADR that replaces an older one (for example ADR-0009 if a broker is chosen) marks it `Superseded` and links to it.
- Each member prepares a short account of one rejected option of the ADR they contributed to.

---

## 5. Dependencies between the features

| Feature     | Depends on | Notes |
| ----------- | ---------- | ----- |
| AI-NODE     | Workflow engine, key paths | Its model calls also benefit from ENG-ASYNC (slow provider). Its runs appear in the SYS-OBS records. |
| ENG-ASYNC   | Docker Compose, broker / job queue | Must keep queued work while the worker is stopped. Today the hooks run inside the API process (ADR-0009): choosing a broker means a new ADR that supersedes it. |
| SYS-OBS     | Workflow engine (`run_workflow`) | One store of run records read by the history, the metrics and the web views. |
| ENG-ADMIN   | Authentication (`is_superuser`), SYS-OBS | Links to the execution records instead of copying them. |
| SEC-CRYPTO  | A service that stores third party tokens | Nothing to encrypt before the first OAuth2 service. The key shares its provisioning with SYS-SECRETS. |
| SYS-SECRETS | — | Each feature that adds a secret adds it to `.env.example`. |
| SYS-HEALTH  | The hook scheduler | Reports whether the hooks runner is alive. |
| ENG-ADR     | — | Records the decisions of the other features. |
