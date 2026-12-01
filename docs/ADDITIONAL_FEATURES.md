# AREA — Selected additional features

> This document lists **the additional features the group selected** from the catalogue, and what each of them requires.
> Sources: [`docs/specifications/area-project.pdf`](specifications/area-project.pdf) (feature catalogue and difficulty) and [`docs/specifications/area-additional_features.pdf`](specifications/area-additional_features.pdf) (detail of each feature).

---

## 1. Selected features

| # | Id            | Name                     | Difficulty | Customer need                                                                                          |
| - | ------------- | ------------------------ | ---------- | ------------------------------------------------------------------------------------------------------ |
| 1 | **AI-NODE**   | Autonomous AI node       | 3          | *"Use a language model as a workflow capability without making the whole engine depend on one provider."* |
| 2 | **AI-PROMPT** | Prompt versioning        | 1          | *"When a prompt change breaks the sorting, I want the old one back tonight and the two compared."*     |
| 3 | **ENG-ASYNC** | Asynchronous execution   | 3          | *"A slow partner must not hold the whole product hostage or lose work."*                               |
| 4 | **ENG-RETRY** | Retries and idempotency  | 2          | *"Transient errors should recover without performing the same side effect four times."*                |

**D = 3 + 1 + 3 + 2 = 9.**

---

## 2. Subject requirement

| Requirement (`M` = group members) | Our value | Valid for |
| --------------------------------- | --------- | --------- |
| `D ≥ 2 * M`                       | D = 9     | `M ≤ 4`   |

---

## 3. Features in detail

Each feature lists the acceptance criteria from the catalogue (what must be demonstrated) and how we plan to meet them.

### 3.1 AI-NODE — Autonomous AI node (difficulty 3)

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

### 3.2 AI-PROMPT — Prompt versioning (difficulty 1)

**Acceptance criteria**

- [ ] Every instruction sent to a model lives in a **versioned artifact outside the source code**, with a version identifier and a date.
- [ ] The version a node uses is **configuration**; a rollback takes effect on the next run without touching the source code.
- [ ] **One command** runs two versions over a committed set of **at least ten inputs** and prints the same named measure for each, side by side.
- [ ] The command runs with **no model available**, on a deterministic implementation (shared with AI-NODE, counted once).
- [ ] At least **two dated comparisons** are committed with the version identifiers they compared.

**Planned approach**

- Prompts stored as files (e.g. `prompts/<use_case>/<version>.yaml`) with `id`, `version`, `date` and the instruction text.
- The prompt version is a parameter of the AI node instance (or a server setting), so a rollback is a configuration change.
- A comparison command runs two versions over a committed input set (≥ 10 emails to classify) and prints e.g. **accuracy** per version.

### 3.3 ENG-ASYNC — Asynchronous execution (difficulty 3)

**Acceptance criteria**

- [ ] Workflow execution continues **outside the request** that triggered it; the request answers before the work is finished.
- [ ] An existing **broker or job queue** carries pending work, and the choice is justified.
- [ ] A **worker separate from the application server** can be stopped, work queued, then restarted **without losing that work**.
- [ ] Third-party waits are bounded by **documented timeouts**.
- [ ] Worker capacity can be changed through **configuration**, not source changes.

**Planned approach**

- Hooks and API calls enqueue a workflow run; one or more worker containers (Docker Compose service) consume the queue.
- The broker / job queue is **to be decided in a dedicated spike**, with the choice justified (durability when the worker is down is the key criterion).
- Every outbound HTTP call to a service (Gmail, Drive, Discord, Telegram) has a documented timeout.
- Worker count and concurrency are environment variables.

### 3.4 ENG-RETRY — Retries and idempotency (difficulty 2)

**Acceptance criteria**

- [ ] Failed nodes are retried automatically a **bounded number of times with growing delays**, stated before the evaluator provokes a failure.
- [ ] Retries do **not require a broker** (this feature never requires ENG-ASYNC).
- [ ] A side-effecting REAction is **protected against duplicate effects** during retry, and the mechanism is explained.
- [ ] Exhausted work is kept in a **dead letter store** where it can be inspected and **replayed**.
- [ ] The evaluator removes the cause of failure and **replays a dead-lettered run successfully**.
- [ ] Retry policy, attempts and delays are **configuration**.
- [ ] The group explains how **retry, persistence and idempotence** depend on each other in the architecture.

**Planned approach**

- Exponential backoff (e.g. 3 attempts: 2 s, 4 s, 8 s), values set in configuration.
- An **idempotency key** per (run, node) stored in the database before the side effect; a retry checks it before calling the service again (e.g. no second email sent, no second Discord message).
- A `dead_letters` table storing the failed run, node, inputs and last error, with an endpoint to list and replay entries.

---

## 4. Dependencies between the features

| Feature   | Depends on | Notes |
| --------- | ---------- | ----- |
| AI-PROMPT | — (AI-NODE not required) | Shares the deterministic model implementation with AI-NODE; it counts once. |
| ENG-RETRY | — (ENG-ASYNC not required) | Works without a broker; when ENG-ASYNC is in place, retries run in the worker. |
| AI-NODE   | Workflow engine, key paths | Its model calls also benefit from ENG-RETRY (transient provider errors) and ENG-ASYNC (slow provider). |
| ENG-ASYNC | Docker Compose, broker / job queue | Must keep queued work while the worker is stopped. |
