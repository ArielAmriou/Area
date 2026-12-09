# ADR-0008: Keep the database models central and the queries in their module

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Leroy Antoine, Pierrick Simon
- **Scope:** backend, persistence

## Context and problem

[ADR-0007](0007-use-modular-monolith-with-workers-backend-architecture.md) organises the backend into modules under `backend/app/modules/`, shared by the API, the scheduler and the workers. It does not say where the database code lives.

Several modules and processes need the same tables: `users`, `workflows`, `hooks`, `jobs`. Two questions came up during the base architecture work:

1. **Where do the models go?** They were first moved into the modules (for example `modules/auth/models.py`). Models spread over many folders are harder to see as a whole, and the table of one module looks private to it. Alembic also needs every models file to be imported in `migrations/env.py`, by hand.
2. **Where do the queries go?** The scheduler wrote its own `select(Hook)`, `update` and `insert` directly in `app/scheduler.py`, so database access was spread over the code that uses it.

## Decision drivers

- One place to see the whole schema
- Adding a model must not mean editing the migrations folder by hand
- Each module is the one place that knows how its own tables are queried
- Database access is easy to find, review and change
- Keep the structure simple for a small team

## Considered options

### Option 1: Models and queries inside each module

Each module has its own `models.py` and its own queries.

- **Pros:** a module is fully self-contained.
- **Cons:** the schema is spread over many folders. Every new models file must be imported in `migrations/env.py`. A table shared by several modules looks like it belongs to one of them.

### Option 2: Central models, queries written wherever they are needed

Models in `app/models/`, but each caller writes its own queries. This was the state of `scheduler.py`.

- **Pros:** nothing more to build.
- **Cons:** the same queries get written several times, and database access cannot be reviewed in one place.

### Option 3: Central models, queries in the module that owns the table

Models in `app/models/`. The queries on a table live in a `repository.py` inside the module that owns it, for example `modules/hooks/repository.py` for the hook queries.

- **Pros:** the whole schema is in one place, and `migrations/env.py` only needs `import app.models`. Each module keeps its own queries, so the modular structure of ADR-0007 is respected.
- **Cons:** a feature that adds a table touches two places (`app/models/` and the module). A query across several modules becomes several calls.

## Decision

We choose **Option 3**.

- **Models**: one file per table in `backend/app/models/`, each imported in `backend/app/models/__init__.py` so that Alembic sees it. Models inherit from `Base` (`app/core/database.py`).
- **Queries**: the `select`, `insert`, `update` and `delete` statements on a table live in `backend/app/modules/<module>/repository.py`, in the module that owns that table. For example, the queries on `Hook` are in `modules/hooks/`.
- **Use by other code**: the scheduler, the workers and the other modules do not write queries on that table. They call the functions the module exposes in its `__init__.py`, and do not import its `repository.py` directly.
- **Transactions**: the functions receive the session (`db: Session`). The caller (a route, the scheduler or a worker) opens the session and the transaction.

## Consequences

### Positive

- The whole schema can be read in `app/models/`, and a new table needs no change in `migrations/env.py`.
- A module is the only place where its tables are queried, so a change in a table is mostly local to its module.
- A query is written once and reused by the API, the scheduler and the workers.

### Negative

- **The models are shared but the queries are not.** Nothing prevents a module from importing another module's table and querying it itself. The rule only holds through code review.
- **Queries that cross modules** (for example workflows with the name of their owner) become several calls. This is slower and more verbose, but keeps the modules independent. Links between modules should go through ids such as `user_id`.
- Adding a table means two places: the model in `app/models/` and the queries in the module.
- Nothing checks the rule automatically. A check would need a new tool, which requires the team's approval.

### Neutral

- Existing queries must be moved out of `app/scheduler.py` into the repository of the module that owns the table.
- The backend README must describe this layout and the steps to add a model.

## Links

- Related: [ADR-0002](0002-use-postgresql-persistence-stack.md), [ADR-0007](0007-use-modular-monolith-with-workers-backend-architecture.md)
