# [Spike][Back] Application server stack selection — Decision

> This spike settles **the back-end stack** (language + framework and the layers around it) and ends with **a decision**, not production code. The POC is limited to **2 hours** per candidate.
> Each evaluated technology has its own sheet, made from [TEMPLATE.md](TEMPLATE.md), in `spikes/backend/<technology>/SPIKE.md`.
> This document feeds the Milestone 1 deliverable: the back-end *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).

---

## 1. Question

**Which language and framework should we use for the AREA application server?**

**Answer: Python with FastAPI.**

---

## 2. POC objectives

Every candidate implements the **same three things**, so the comparison is fair:

| # | Objective                  | What it must do                                                                                     |
| - | -------------------------- | --------------------------------------------------------------------------------------------------- |
| 1 | **Health route**           | `GET /health` returns a 200 with a small JSON body.                                                 |
| 2 | **External API call**      | A route calls a public third-party API (e.g. Open-Meteo), and returns part of its response.         |
| 3 | **Login (no database)**    | Username / password checked against an in-memory user list, returns a token; a protected route reads it. |

Out of the POC: database, real OAuth2 / OIDC providers, workflow engine, Docker.

Results per candidate (details in each sheet):

| Objective          | [FastAPI](fastApi/SPIKE.md) | [Django](django/SPIKE.md) | [Rust / Axum](rust/SPIKE.md) |
| ------------------ | --------------------------- | ------------------------- | ---------------------------- |
| Health route       | OK                          | OK                        | OK                           |
| External API call  | OK (async, httpx)           | OK (sync, requests)       | OK (async, reqwest)          |
| Login (no DB)      | OK                          | With effort               | With effort                  |
| Time spent         | 1h30                        | 1h15                      | 1h30                         |

---

## 3. Context

### 3.1 Specifications requirements that constrain the server

> Source: `docs/specifications/area-project.pdf`. Check the ones the choice must specifically address.

- [x] **Business logic on the server**: clients only handle presentation; rules live in the application server.
- [x] **OpenAPI contract**: the server serves an OpenAPI description of its HTTP API **with a browsable interface**; it is the contract between clients and server. Tests must prove the description matches the implementation.
- [x] **Authentication**: local account (username / password) with account confirmation, sign-in through an external provider using **OIDC**.
- [x] **Delegated access**: subscription to third-party services through their authorization mechanism (commonly **OAuth 2.0**), with stored credentials for unattended actions.
- [x] **Workflow engine**: trigger node, optional condition with 2 branches, reactions (at least 4 in the demo); structural validity checked on save; **hooks run autonomously**.
- [x] **Service discovery**: a machine-readable endpoint describing Services, Actions and REActions (ids, descriptions, parameters), documented and versionable.
- [x] **Many outbound HTTP calls** to third-party services (polling, webhooks, reactions).
- [x] **Docker Compose**: the whole product builds and runs reproducibly.
- [x] **CI**: lint, tests and build on every contribution, deploy without manual steps.
- [x] **Tests**: unit and functional tests on important success and failure paths.

### 3.2 Selected additional features that affect the server

- [ ] SYS-HEALTH: health checks
- [ ] ENG-ASYNC: asynchronous execution
- [ ] ENG-RETRY: retries and idempotency
- [ ] ENG-EXT: extensible connectors
- [ ] SEC-AUTH: authentication hardening
- [ ] SEC-SSRF: SSRF protection
- [ ] SEC-CRYPTO: encryption at rest
- [ ] SEC-DEPS: dependency scanning
- [ ] SYS-OBS: observability
- [ ] Other: ...

### 3.3 Team

- **Technologies already known:** Python (whole team), JavaScript / Express. One of the four developers had already used FastAPI. <!-- TODO: check -->
- **What we don't know:** Rust and Django (nobody had used them before the spike); OIDC / OAuth2 flows on the server side; background job runners.

---

## 4. Layers and evaluation level

> - **POC**: language + framework, evaluated with the three objectives of §2. One sheet per candidate.
> - **Docs**: secondary layers, compared from documentation.
> - **Default**: tooling, default choice without comparison, simply justified.

| Layer                          | Candidates (suggested)                                         | Level   | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | -------------------------------------------------------------- | ------- | ------ | -------- | ---------------- | ------------------ |
| Language + web framework       | Python / FastAPI, Python / Django, Rust / Axum                 | POC     | [FastAPI](fastApi/SPIKE.md), [Django](django/SPIKE.md), [Rust](rust/SPIKE.md) | **Python / FastAPI** | Highest score (§5.2): async by default, OpenAPI built in, all three objectives done without extra work. | Django: no API layer or OpenAPI without DRF / Ninja, sync by default, manual JSON parsing. Rust: nobody in the team knows it, OpenAPI and auth all to build. |
| OpenAPI generation             | Built-in (FastAPI), DRF + drf-spectacular / Django Ninja, utoipa (Rust) | POC     | Same as above | **FastAPI built-in** | `/openapi.json`, Swagger UI (`/docs`) and Redoc (`/redoc`) generated from the code with no configuration. | Extra libraries, not tested in the Django and Rust POCs. |
| Auth (local + OIDC + OAuth2)   | `fastapi.security`, Authlib, Django auth, hand-made            | POC / Docs | [FastAPI](fastApi/SPIKE.md) | **`fastapi.security` + PyJWT + pwdlib (Argon2) + Authlib** | Bearer flow built in (tested in the POC); JWT and Argon2 hashing follow the FastAPI docs; Authlib covers OIDC sign-in and OAuth2 clients for services. | Hand-made OIDC / OAuth2 is error-prone and a security risk. |
| HTTP client (external APIs)    | httpx, requests, aiohttp                                       | POC     | [FastAPI](fastApi/SPIKE.md) | **httpx** (`AsyncClient`) | Async, tested in the POC, same API as `requests`, also used for tests. | `requests` is sync and blocks async routes; aiohttp has a less familiar API. |
| Background jobs / scheduler    | Celery, ARQ, APScheduler, Taskiq                               | Docs    | -      | **TODO** (proposal: APScheduler first, ARQ if a queue is needed) | Hooks must run autonomously (polling triggers, reactions). | **TODO**: compare from the docs. |
| Validation / schemas           | Pydantic                                                       | Docs    | -      | **Pydantic v2** | Comes with FastAPI, validates request bodies and parameters (422) and feeds the OpenAPI schema. | Alternatives would duplicate what FastAPI already uses. |
| Tests                          | pytest (+ FastAPI `TestClient`), Schemathesis                  | Default | -      | **pytest + `TestClient`, Schemathesis** | Python standard; Schemathesis tests the API against its OpenAPI description, as the specifications require. | - |
| Lint / format                  | Ruff, Black + Flake8                                           | Default | -      | **Ruff** (+ mypy) | One fast tool for lint and format; mypy checks the type hints FastAPI relies on. | - |
| Dependency scanning            | pip-audit, Dependabot, OSV-Scanner                             | Default | -      | **pip-audit + Dependabot** | pip-audit runs in CI, Dependabot opens update PRs on GitHub. | - |
| Production server (Docker)     | Uvicorn, Gunicorn + Uvicorn workers                            | Default | -      | **Uvicorn** | Already used in the POC; the FastAPI docs recommend one Uvicorn process per container. | - |

---

## 5. Comparison

### 5.1 Criteria weights

> The specifications require relevant criteria **including security**. Weights from 1 to 3, used in the sheets.

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        | 2      |
| OpenAPI / Swagger support       | 2      |
| Authentication support          | 3      |
| External API calls (async)      | 3      |
| Ease of writing routes          | 3      |
| Team familiarity                | 1      |

### 5.2 Grid

> Copy the scores from the sheets × weights. Score from 1 to 5, shown as `score × weight = points`. Max total: 70.
> `*` = estimate, not tested in the POC.

**Layer: Language + web framework**

| Criterion (weight)              | FastAPI     | Django       | Rust / Axum  |
| ------------------------------- | ----------- | ------------ | ------------ |
| Security (2)                    | 4 × 2 = 8   | 4 × 2 = 8    | 4 × 2 = 8    |
| OpenAPI / Swagger support (2)   | 5 × 2 = 10  | 3* × 2 = 6   | 3* × 2 = 6   |
| Authentication support (3)      | 3 × 3 = 9   | 4 × 3 = 12   | 3 × 3 = 9    |
| External API calls (async) (3)  | 5 × 3 = 15  | 3 × 3 = 9    | 4 × 3 = 12   |
| Ease of writing routes (3)      | 4 × 3 = 12  | 4 × 3 = 12   | 5 × 3 = 15   |
| Team familiarity (1)            | 2 × 1 = 2   | 3 × 1 = 3    | 0 × 1 = 0    |
| **Total**                       | **56 / 70** | **50 / 70**  | **50 / 70**  |

The Django and Rust sheets also score Docker build, Tests / CI tooling and Maturity. These criteria are not weighted here and the FastAPI sheet does not score them, so they are left out of the total.

**Reading the grid:**

- FastAPI wins on the two criteria where it is clearly ahead: **OpenAPI** (built in, a hard requirement of the specifications) and **async external calls** (the core of the workflow engine).
- Django scores better on authentication (hashing and signed tokens built in), but its OpenAPI score is an estimate: Django alone serves no OpenAPI description, so DRF or Django Ninja would be needed.
- Rust is the most pleasant for writing routes, but nobody in the team knows it, and OpenAPI, auth and error handling all have to be built.

---

## 6. Acceptance criteria

- [x] Every candidate implements the three objectives of §2 (health, external API call, login without DB)
- [x] Every layer in §5 has a selected technology (or "none", justified) <!-- TODO: background jobs still to confirm -->
- [x] One sheet per POC candidate and a filled grid (§5.2)
- [x] Security is one of the criteria in every sheet
- [x] Remaining risks and unknowns are listed

---

## 7. Log

> Write as you go, **including dead ends** (material for the post-mortem).

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
| 2026-11-27 | FastAPI POC: health, Open-Meteo call with httpx, bearer login with `OAuth2PasswordBearer` (1h30) | All OK. Dead end: routes in a file are not registered unless the file is imported in `main.py`; `APIRouter` + `include_router()` fixes it. |
| 2026-11-29 | Rust / Axum POC: health, call with reqwest, login with Argon2 (1h30) | All done. Dead ends: compiler errors while learning the language (`?` outside a `Result`, type inference on `Router`, bytes vs `String`), all fixed quickly with the compiler messages. |
| 2026-11-29 | Django POC: health, GitHub call with requests, login with Argon2 and signed tokens (1h15) | All done. Dead ends: auth docs assume a database, `403` CSRF on `POST /login` (`@csrf_exempt`), manual JSON parsing bugs (`str(request.body)`), missing `401` status. |
| 2026-11-30 | Comparison and grid (§5.2) | FastAPI selected (56 / 70). |
<!-- TODO: add or fix rows (times, other attempts) -->

---

## 8. Results

### 8.1 Summary (3-5 lines)

Three candidates were tested on the same three objectives: FastAPI, Django and Rust / Axum. All three can do the job, but **FastAPI scores highest (56 / 70 vs 50 / 70)**. It serves an OpenAPI description with Swagger UI out of the box, which is a hard requirement of the specifications, and its async routes with httpx fit a server that makes many outbound calls. Python is known by the team, unlike Rust. The main gaps are OIDC / OAuth2 (Authlib) and background jobs, which no framework covers alone.

### 8.2  Remaining risks and unknowns

- **OIDC / OAuth2 not tested**: no candidate tried a real provider. Authlib with FastAPI must be validated early (sign-in + one third-party service).
- **Background jobs not chosen**: hooks must run autonomously; the scheduler / queue (APScheduler, ARQ, Celery) is still to compare.
- **POC auth is not production-ready**: the token is the username and passwords are in plain text. Production needs hashed passwords (Argon2) and signed JWTs with an expiry.
- **Route registration**: routes must be registered with `APIRouter` + `include_router()` to avoid forgotten imports.
- **Input validation**: every parameter and body must be typed (Pydantic) to be validated; untyped parameters (like `/weather` in the POC) are not.
- **Python performance** under many concurrent outbound calls was not measured.
- **Grid partly based on estimates**: OpenAPI for Django and Rust was not tested.

### 8.3 Decision

**Python / FastAPI is selected for the AREA application server**, with the stack in §8.2.

> **Approved by:** @... on `YYYY-MM-DD` <!-- TODO -->

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.4 Next steps

- [ ] Write / update the back-end technology selection document (Milestone 1)
- [ ] Initialise the server with the selected stack (config, lint, Dockerfile, CI)
- [ ] Choose the background job / scheduler layer (§4)
- [ ] Spike Authlib: OIDC sign-in + OAuth2 access to one third-party service
- [ ] Create the implementation tickets
- [ ] Delete or archive the POC code

---

## Reminders

- **2-hour POC per candidate, no more.**
- **No gold-plating**: the POC is throwaway, the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live.
