# ADR-0010: Dispatch REActions through an explicit registry

- **Status:** Proposed
- **Date:** 2026-12-11
- **Deciders:** Leroy Antoine
- **Scope:** backend

## Context and problem

A workflow is stored in the database, so a REAction can only be named by data: a string key and a JSON object of parameters. The workers need a way to turn that key into the right Python function, to check the parameters, and to give the function what it needs to act for the owner of the workflow and to chain REActions.

## Decision drivers

- Adding a REAction must not change the workers (3)
- Only functions meant to be run can be reached from a stored key (3)
- Parameters can be checked without running the REAction (2)
- Easy to read for a team new to FastAPI (2)

## Considered options

### Option 1: `if` / `match` on the key

- **Pros:** nothing to learn.
- **Cons:** the dispatching code grows with every REAction and mixes with the services.

### Option 2: Explicit dictionary, key to (Pydantic model, function)

- **Pros:** every available REAction is listed in one file. The model checks the parameters, and can describe them to the clients later (`model_json_schema()`).
- **Cons:** each new REAction must be added to the dictionary by hand.

### Option 3: `@register` decorator

- **Pros:** the function declares its own key.
- **Cons:** a module that is never imported silently registers nothing.

### Option 4: Find the function from its name (`getattr`, dynamic import)

- **Pros:** no list to maintain.
- **Cons:** the stored key designates the code directly, which can expose functions never meant to be run.

## Decision

We choose **option 2**, in `backend/app/modules/connectors/registry.py`, because only listed functions can run and the workers never change when a REAction is added.

- Keys are `<service>.<name>`, for example `discord.post_message`.
- Each REAction has the signature `(params, user_id: int, previous_node: dict | None) -> dict`. `params` is the validated model of that REAction. The returned `dict` is the input of the next node.
- The workers call a single function: `run_reaction(key, params, user_id, previous_node)`.
- Credentials are to be read from the database with `user_id`. They never travel in `params` or in the queue.
- Explicit parameters were preferred to a context object, because there are only two of them.
- `run_reaction` also links the previous node to the current one: see [ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md).

## Consequences

### Positive

- Adding a REAction is one model, one function and one line in the registry.
- Unknown keys and invalid parameters raise `ValueError` before anything runs.

### Negative

- A new argument common to all REActions means changing every function.
- `params` is typed `Any` in the function type: mypy does not check that a model matches its function.
- REActions are `async`: a worker thread must run them with `asyncio.run()`.

### Neutral

- Actions use the same pattern in the same file: `ACTIONS` maps a key to an `Action(service, name, description, model, check, next_run)`. `REACTIONS` maps a key to a `Reaction(service, name, description, model, run)`. The catalogue routes `GET /actions` and `GET /reactions` (`connectors/router.py`) are read from these two dictionaries, with the JSON Schema of each `model`: there is no second list.
  - `check(params, user_id: int, state: dict) -> (list[dict], dict)` returns the new events (empty: nothing triggered, each event runs the workflow once) and the new state of the hook (for example the last item seen). The worker calls it through `check_action(key, params, user_id, state)`.
  - `next_run(params, after: datetime, created_at: datetime | None) -> datetime | None` returns when to check again; `None` means never again. The scheduler calls it through `next_run_at(key, params, after, created_at)`.
  - Example: the timer always triggers and its next run depends on its `type`; a polling action (such as new GitHub PRs) calls the service in `check`, keeps the last PR seen in `state`, and runs again 1 minute later.
- Not decided here: retries when a REAction fails, storage of the credentials, and whether the workers should run in a separate process (which would need a shared queue).

## Links

- How to add a REAction: [Add and run REActions](../backend/ADD_AND_RUN_REACTIONS.md)
- How to add an action: [Add and run actions](../backend/ADD_AND_RUN_ACTIONS.md)
- Related: [ADR-0007](0007-use-modular-monolith-with-workers-backend-architecture.md), [ADR-0008](0008-keep-models-central-and-queries-in-their-module.md)
