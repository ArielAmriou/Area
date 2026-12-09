# ADR-0007: Use a modular monolith with workers as the back-end architecture

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Leroy Antoine, Pierrick Simon
- **Scope:** backend

## Context and problem

[ADR-0001](0001-use-python-fastapi-backend-stack.md) chose the language and the framework. It did not say how the application server is split into parts and processes.

AREA has to run **hooks** continuously, with no client open, and call external services that are sometimes slow. A workflow is data stored in the database, not a program. The team is a group of students with a few weeks of development, an MVP due at week four, and a handful of users during demonstrations. Nobody had built a distributed system before.

We need to decide how the server is organised in code and at runtime.

## Decision drivers

- Hooks run with no client open, independently of the API
- The API stays responsive when an external service is slow
- No work lost when a process crashes
- Time to reach the MVP and learning curve of the team
- Data consistency (one database, simple transactions)
- Several developers working in parallel, one module each
- Room to evolve later (for example a dedicated queue)

## Considered options

The three options are detailed in the [architecture comparison](../../spikes/architecture/COMPARISON_EN.md).

### Option 1: Monolith

One program, one process: the API, the hooks, the workflow execution and the connectors run together.

- **Pros:** simplest to set up and debug. One container. Instant internal calls. One database, with transactions.
- **Cons:** the single process is a single point of failure, and a crash loses the work in progress. Background work and user responses share the process. With two replicas, every hook runs twice. Code drifts towards tight coupling without splitting rules.

### Option 2: Modular monolith with workers

One codebase organised into modules, run as three kinds of processes: the API, a scheduler (exactly one) and workers (one or more). They communicate through a job queue.

- **Pros:** hooks run continuously, independently of the API. A slow external service only keeps the workers busy. A crash does not take down the API, and queued jobs are not lost. Capacity is added with configuration. One database keeps consistency simple. Prepares the ENG-ASYNC, ENG-RETRY and SYS-OBS catalogue features.
- **Cons:** more moving parts than a monolith (three processes and a queue). An interrupted job may run twice. The scheduler and PostgreSQL remain single points of failure. Module boundaries are not enforced by the language.

### Option 3: Microservices

Several small services, each with its own code, container and often its own database, talking over the network behind an API gateway.

- **Pros:** failures stay isolated, fine-grained scaling, independent deployment, high learning value.
- **Cons:** every call between services can fail, so timeouts, retries and idempotency are needed inside the backend. Data consistency is hard across several databases. Debugging needs tracing. Many containers. Boundaries chosen too early are costly to change. Too heavy for the team and the deadline.

## Decision

We choose **a modular monolith with workers**. It keeps the simplicity of a monolith (one codebase, one database, simple transactions) while moving background work out of the API process, which is what hooks and slow external calls require. Microservices solve problems of large organisations that AREA does not have.

- The code is organised into **modules** (`auth`, `services`, `workflows`, `hooks`, `connectors`) under `backend/app/modules/`, shared by all processes.
- The processes are **one image with several entry points**: the API, a scheduler (exactly one) and the workers. In Docker Compose they are separate services started with different commands.
- For the MVP, the **job queue is a PostgreSQL table**, taken with `SELECT ... FOR UPDATE SKIP LOCKED`. It avoids an extra technology at the start.

This ADR does **not** choose the scheduler or worker library. That choice is still open and needs its own decision.

## Consequences

### Positive

- The API stays responsive, hooks run with no client open, and a crashing worker loses no job.
- One database and one codebase: transactions, debugging and testing stay simple.
- Capacity is added by starting more workers.
- The modules keep the option to split or to move the queue to a broker later.

### Negative

- **Three processes to run and monitor**, and a queue to design.
- **REActions must be idempotent**: a job interrupted by a crash is picked up again and may run twice.
- **PostgreSQL holds both the data and the queue.** If it goes down, everything stops, and the queue adds load to it.
- **The scheduler must be unique**, and it is a single point of failure for background work. It must restart automatically.
- **Module boundaries are not enforced by the language.** Without written rules and review, the code drifts towards tight coupling.
- The API, the scheduler and the workers share one image: changing a module means redeploying them together.
- Asynchronous work is harder to test and debug. Errors in the workers are invisible to users without an execution history.
- If every worker waits on a slow external service, other workflows fall behind: timeouts and enough workers are needed.

### Neutral

- The queue can move to a dedicated broker (Redis with ARQ, Dramatiq, Celery or Taskiq) if the need arises, for example with ENG-ASYNC. That change will be a new ADR that supersedes this one.
- How modules access the database is a separate decision: [ADR-0008](0008-keep-models-central-and-queries-in-their-module.md).

## Links

- Evidence: [spikes/architecture/COMPARISON_EN.md](../../spikes/architecture/COMPARISON_EN.md) ([French version](../../spikes/architecture/COMPARISON_FR.md))
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0002](0002-use-postgresql-persistence-stack.md)
