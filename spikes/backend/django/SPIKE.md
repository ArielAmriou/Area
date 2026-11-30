# Django — Back-end spike

> Recap sheet for Django, made from [TEMPLATE.md](../TEMPLATE.md).
> The comparison and final choice are made in [DECISION.md](../DECISION.md).

---

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | Django 6.1.3 (+ argon2-cffi, requests)       |
| Language            | Python 3.12                                  |
| Evaluated by        | Leroy Antoine                                |
| Date                | `2026-11-29`                                 |
| Time spent          | 1h15                                         |

---

## Overview

Django is a full-featured Python web framework. It generates a project structure (project, apps, `manage.py`) and includes many building blocks: routing, password hashing, authentication, signing and CSRF protection. We are considering it for AREA to find out whether it can be used to build the application server quickly and cleanly.

**The framework covers a lot out of the box, but the documentation is dense.** It is very thorough, but hard for a beginner to skim: for instance, the authentication page describes the full system (`User` model, sessions), which requires a database.

The POC uses Django alone, without a dedicated API layer (Django REST Framework or Django Ninja). Starting point: no prior experience with Django, and back-end experience limited to JavaScript (Express), then to the Rust spike done just before.

---

## POC objectives

### 1. Health route

- **Goal:** `GET /health` returns a 200 with a small JSON body.
- **How it was done:** one view returning a `JsonResponse`, declared in `api/urls.py`, which is included by `config/urls.py` ([views.py](poc/api/views.py)).
- **Result:** OK

### 2. External API call

- **Goal:** a route calls a public third-party API and returns part of its response.
- **How it was done:** `GET /fetch` calls `https://api.github.com/events` with `requests` (synchronous) and returns the whole JSON response under a `response` key. There is no error handling and no timeout: the HTTP status of the external API is not checked, so a GitHub error (e.g. rate limit exceeded) is returned with a `200`. An unreachable API or a non-JSON response causes a `500`, and `requests` waits indefinitely by default.
- **Result:** OK

### 3. Login (no database)

- **Goal:** username / password checked against an in-memory user list, returns a token; a protected route reads it.
- **How it was done:** only Django built-in utilities (`argon2-cffi` is needed for the Argon2 hasher), no external auth library ([views.py](poc/api/views.py)):
  - `POST /login` takes `{"username", "password"}`, looks the user up in a hardcoded in-memory dict, verifies the password with `make_password` / `check_password` and returns `{"access_token", "token_type": "bearer"}`, or `401`. The stored password is hashed on each login attempt for a known user;
  - the token is the username, timestamped and signed with `django.core.signing`;
  - `GET /me` is the protected route: it reads the `Authorization: Bearer <token>` header, checks the signature and the age of the token (1 hour maximum), and returns the username, or `401`.
- **Result:** With effort

---

## Fit with the specifications

### 1. OpenAPI description + browsable interface

- **Specifications:** the server serves an OpenAPI description of its HTTP API with a browsable interface; it is the contract with the clients.
- **Question:** is the description generated from the code, and is a Swagger / Redoc UI available out of the box?
- **Answer:** not evaluated in the POC. Django alone was used; the API layers that could provide it (Django REST Framework, Django Ninja) were not tried.  **Result:** Not evaluated

### 2. Authentication (local, OIDC) and delegated access (OAuth2)

- **Specifications:** local accounts with confirmation, sign-in with an external OIDC provider, OAuth2 access to third-party services.
- **Question:** what does the framework provide, and what library would we add?
- **Answer:** password hashing and signed, expiring tokens are built in and were used in the POC. Django also has a full authentication system (`User` model, `authenticate()`, sessions), not tried because it requires a database. Using it with tokens rather than sessions (needed by the mobile client), account confirmation, OIDC and OAuth2 were not evaluated.  **Result:** With effort for a basic local login, OIDC / OAuth2 not evaluated

### 3. Outbound calls to third-party services

- **Specifications:** the engine calls many external APIs (actions, reactions).
- **Question:** is there a good (async) HTTP client, and is concurrency handled well?
- **Answer:** `requests` is simple to use but synchronous. An async client, async views, concurrency and background tasks for the hooks were not tried.  **Result:** OK for a single synchronous call, async not evaluated

---

## Security

- **Input validation by default:** none for the JSON body in this setup: it is decoded and read by hand. Missing credentials return `401`, but invalid JSON or a body that is not an object causes a `500`.
- **Auth / token handling (hashing, JWT, expiry):** passwords are verified with Argon2, set with `PASSWORD_HASHERS` (Django's default is PBKDF2). The token is signed (not a JWT) and rejected after 1 hour; its content is readable, and it cannot be revoked individually. **Passwords are hardcoded in plain text and `SECRET_KEY`, which signs the tokens, is committed in `settings.py`**: anyone with the repository can forge a token for a server using this key. CSRF protection, enabled by default, is disabled on `/login`. `DEBUG` is enabled. This is only acceptable for a prototype.
- **Known vulnerabilities (CVE, `pip-audit` / `npm audit`), patch responsiveness:** `pip-audit -r requirements.txt` reported no known vulnerabilities on 2026-11-30. Patch responsiveness was not evaluated.
- **Added attack surface (transitive dependencies):** 3 direct dependencies (Django, `argon2-cffi`, `requests`), 12 pinned packages in `requirements.txt`.

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](../DECISION.md).

| Criterion                       | Score | Comment                                                                                          |
| ------------------------------- |-------|--------------------------------------------------------------------------------------------------|
| Security                        | 4     | Hashing, signing and CSRF protection built in; request body not validated                        |
| OpenAPI / Swagger support       | 3     | Not tested (estimate): via Django Ninja, or DRF + drf-spectacular; not built into Django         |
| Authentication support          | 4     | Hashing and signed tokens built in, used in the POC; OIDC / OAuth2 not evaluated, need a library |
| External API calls (async)      | 3     | One synchronous call with requests; async not tested                                             |
| Ease of writing routes          | 4     | Simple views; URLs declared separately, CSRF exemption needed on POST /login                     |
| Team familiarity                | 3     | No prior experience in django, but experience with python.                                       |
| Docker build                    | 4     | Not tested (estimate): no compilation step; production server (Gunicorn / Uvicorn) to add        |
| Tests / CI tooling              | 4     | Not tested (estimate): test runner built in; lint and format tools (e.g. Ruff) to add            |
| Maturity / community / docs     | 3     | Very rich ecosystem; documentation thorough but dense for a beginner                             |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| All the initial routes done quickly, with no prior knowledge of Django | Imposed project structure, confusing at first (but the same from one project to another) |
| Password hashing and signed tokens built in | Dense documentation, hard for a beginner to skim |
| CSRF protection enabled by default | CSRF protection is designed for HTML forms and has to be handled explicitly for an API |
| No compilation, the development server reloads on every change | No automatic validation of the JSON body in this setup; logic errors only show at runtime |
| Accessible Python syntax | Error handling is not enforced: errors are easy to miss |
| Full authentication system available | Not evaluated: API layer (DRF or Ninja), background tasks, performance, memory usage |

---

## POC

- **Code:** `spikes/backend/django/`
- **How to run:**

  ```sh
  cd spikes/backend/django/poc

  # build
  python -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt

  # run
  python manage.py runserver
  ```

  The server listens on <http://localhost:8000>. The warning about unapplied migrations can be ignored: the POC does not use a database. The routes can be tested manually with Postman.
- **Routes:** `GET /health`, `GET /fetch`, `POST /login`, `GET /me`.

  | Test | Request | Expected result |
  | ---- | ------- | --------------- |
  | Health | `GET /health` | `200` `{"status": "ok"}` |
  | External API | `GET /fetch` | `200` `{"response": [...]}` (GitHub events, if GitHub accepts the call) |
  | Correct credentials | `POST /login`, body `{"username": "antoine", "password": "12345"}` | `200` `{"access_token": "...", "token_type": "bearer"}` |
  | Wrong password | `POST /login`, body `{"username": "antoine", "password": "wrong"}` | `401` `{"error": "invalid credentials"}` |
  | Unknown user | `POST /login`, body `{"username": "nobody", "password": "12345"}` | `401` `{"error": "invalid credentials"}` |
  | Valid token | `GET /me`, header `Authorization: Bearer <access_token>` | `200` `{"username": "antoine"}` |
  | Missing or invalid token | `GET /me`, no header or `Bearer antoine` | `401` `{"error": "invalid token"}` |

- **Dead ends encountered:**
  - Where to put the code: Django generates a project structure with no main file to write yourself. Views went in `api/views.py`, routes in the `urls.py` files.
  - The authentication documentation describes the full system, which requires a database. The password management page (`make_password`, `check_password`) was used instead.
  - `403` *CSRF verification failed* on `POST`: fixed with `@csrf_exempt` on the login view.
  - Login always failing: the whole `request` object was passed to `make_password` instead of the password.
  - Login always failing: the received password was hashed before being passed to `check_password`, which expects plain text.
  - Login always failing: `str(request.body)` returns the Python representation of the bytes (`b'"12345"'`). Fixed with `json.loads(request.body)`.
  - A wrong password returned `200`: the status was not set. Fixed with `status=401`.
