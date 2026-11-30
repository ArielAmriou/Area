# ADR-0001: Use Python and FastAPI as the back-end stack

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Pierrick Simon, Leroy Antoine
- **Scope:** backend

## Context and problem

The AREA application server holds all the business logic. The specifications require it to:

- serve an **OpenAPI description with a browsable interface**, and prove in tests that it matches the code;
- support local accounts, **OIDC** sign-in and **OAuth 2.0** access to third-party services;
- run a workflow engine that makes **many outbound HTTP calls** and runs hooks autonomously;
- build and run with Docker Compose, with lint, tests and a security check in CI.

We need to pick the language, the web framework and the layers around them. The whole team knows Python. Nobody had used Rust or Django before the spike, and one of the four developers had used FastAPI.

## Decision drivers

Weighted criteria from the spike (weight 1-3):

- Authentication support (3)
- Async external API calls (3)
- Ease of writing routes (3)
- Security (2)
- OpenAPI / Swagger support (2)
- Team familiarity (1)

## Considered options

Each candidate built the same 2-hour POC: `GET /health`, a call to a public API, and a login without a database.

### Option 1: Python / FastAPI (56 / 70)

- **Pros:** OpenAPI, Swagger UI (`/docs`) and Redoc generated from the code with no configuration. Async routes with httpx. Bearer authentication built in. All three POC objectives done without extra work.
- **Cons:** no built-in OIDC / OAuth2 client and no scheduler. Route files must be registered explicitly.

### Option 2: Python / Django (50 / 70)

- **Pros:** password hashing, signed tokens and CSRF protection built in. Mature ecosystem.
- **Cons:** no API layer or OpenAPI without DRF or Django Ninja. Synchronous by default. The JSON body has to be parsed by hand, and CSRF protection had to be disabled on the login endpoint.

### Option 3: Rust / Axum (50 / 70)

- **Pros:** the most pleasant for writing routes. Typed input validation and memory safety.
- **Cons:** nobody in the team knows Rust. OpenAPI, auth and error handling all have to be built. Longer compile times affect Docker and CI.

## Decision

We choose **Python with FastAPI**. It scores highest, and it leads on the two criteria most tied to the specifications: a built-in OpenAPI contract and async outbound calls, which are the core of the workflow engine.

The rest of the stack follows from that choice:

| Layer | Choice | Why |
| ----- | ------ | --- |
| Web framework + OpenAPI | **FastAPI** (built-in `/openapi.json`, `/docs`, `/redoc`) | Contract generated from the code; tested in the POC. |
| Validation / schemas | **Pydantic v2** | Ships with FastAPI; returns `422` on invalid input and feeds the OpenAPI schema. |
| Authentication | **`fastapi.security` + PyJWT + pwdlib (Argon2) + Authlib** | Bearer flow tested in the POC; JWT and Argon2 follow the FastAPI docs; Authlib covers OIDC and OAuth2 clients. Hand-made OAuth2 is a security risk. |
| HTTP client | **httpx** (`AsyncClient`) | Async, tested in the POC; `requests` would block async routes. |
| Background jobs | **APScheduler**, then ARQ if a queue is needed | *Still to confirm* (see Negative). |
| Tests | **pytest + `TestClient`, Schemathesis** | Schemathesis checks the API against its OpenAPI description, as the specifications require. |
| Lint / format / types | **Ruff + mypy** | One fast tool for lint and format; mypy checks the type hints FastAPI relies on. |
| Dependency scanning | **pip-audit + Dependabot** | pip-audit fails CI on known CVEs; Dependabot opens update PRs. |
| Production server | **Uvicorn**, one process per container | Used in the POC; recommended by the FastAPI docs for Docker. |

## Consequences

### Positive

- The OpenAPI contract and its browsable UI come for free and stay in sync with the code. Schemathesis checks them in CI.
- Async routes and httpx suit a server that spends most of its time waiting on third-party APIs.
- Python is known by the whole team, and every layer uses standard, well-documented libraries.

### Negative

- **OIDC / OAuth2 was not tested in any POC.** A spike on Authlib (OIDC sign-in plus one third-party service) must be done early.
- **The background job layer is not chosen yet.** APScheduler is only a proposal. With several server replicas, jobs would run twice unless a lock or a queue is added.
- The POC auth is not production-ready: its token is the username and its passwords are in plain text. None of it may be reused.
- Validation only covers typed parameters, and every outbound call needs an explicit timeout and error handling. The POC had neither.
- Python's performance under many concurrent outbound calls was not measured. Part of the grid is estimated: OpenAPI for Django and Rust was not tested.

### Neutral

- Routes must be organised with `APIRouter` + `app.include_router()`, so that no route file goes unregistered.
- Tests, lint, dependency scanning and the production server are default choices that were not compared in a POC.

## Links

- Evidence: [spikes/backend/DECISION.md](../../spikes/backend/DECISION.md), [FastAPI sheet](../../spikes/backend/fastApi/SPIKE.md), [Django sheet](../../spikes/backend/django/SPIKE.md), [Rust sheet](../../spikes/backend/rust/SPIKE.md)
