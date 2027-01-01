# ADR-0017: Expose the AI providers and models through an `ai` router

- **Status:** Proposed
- **Date:** 2026-12-28
- **Deciders:** Leroy Antoine
- **Scope:** backend

## Context and problem

In the settings of the AI node ([ADR-0016](0016-add-an-ai-node-behind-a-provider-interface.md)), the front shows a drop-down of providers, then a drop-down of the models of the chosen provider. The node itself is listed by `GET /reactions`, but the providers and their models are not node types: the server must expose them somewhere else.

## Decision drivers

- `GET /reactions` stays a read-only catalogue of node types (2)
- The routes of the AI feature stay together as it grows (provider key, cache, tests) (2)
- Same layout as the other services: one folder per service (1)

## Considered options

### Option 1: Add the routes to the `connectors` router

- **Pros:** nothing to register.
- **Cons:** `connectors/router.py` is the generic catalogue and the public `/about.json`. Mixing in routes that call an external vendor and depend on a key makes it a second thing.

### Option 2: A dedicated `ai` router, in `connectors/ai/router.py`

- **Pros:** the AI routes live in the AI folder. The catalogue stays unchanged.
- **Cons:** one more `include_router()` line in `app/main.py`.

## Decision

We choose **option 2**: `ai/router.py`, with the prefix `/ai`, registered in `app/main.py`.

- `GET /ai/providers`: the providers (`key`, `name`) for the first drop-down.
- `GET /ai/providers/{provider}/models`: the model ids of one provider, for the second drop-down. It calls the vendor with the key of the user, so the answer is cached in memory for a few minutes. An unknown provider is a `404`, a missing key a `503`, a vendor error a `502`. Each model is `{id, paid_only}`: `paid_only` is true when a free API key cannot use it, as listed by the provider (vendors do not say it in their model list).
- Both routes need a login, like `/reactions`.
- The route to store a key per user is not part of this decision: it comes with the key table, which the team has still to agree on.

## Consequences

### Positive

- `connectors/router.py` is untouched, and the AI routes can grow in their own file.

### Negative

- One more router to register and to document. The in-memory cache is per process and forgets everything on restart, which is fine with a single API process ([ADR-0009](0009-use-apscheduler-in-api-process-for-hooks.md)).

### Neutral

- The list of providers is read from `PROVIDERS`: a new provider shows up in the drop-down without touching the router.

## Links

- Related: [ADR-0016](0016-add-an-ai-node-behind-a-provider-interface.md)
