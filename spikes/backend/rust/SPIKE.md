# Rust (Axum) — Back-end spike

> Recap sheet for Rust with Axum, made from [TEMPLATE.md](../TEMPLATE.md).
> The comparison and final choice are made in [DECISION.md](../DECISION.md).

---

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | Axum 0.8.9 (+ Tokio, reqwest, argon2, serde_json) |
| Language            | Rust (2024 edition)                          |
| Evaluated by        | Leroy Antoine                                |
| Date                | `2026-11-29`                                 |
| Time spent          | 1h30                                         |

---

## Overview

Axum is a Rust web framework for building HTTP APIs, running on the Tokio async runtime. Routes are plain async functions, and incoming data is extracted and checked against the declared types. We are considering it for AREA to find out whether Rust can be used to build the application server quickly and cleanly.

**The ecosystem covers the needs of the POC.** There is a mature crate for each one (Axum, reqwest, argon2, serde_json), with examples on docs.rs. APIs change between versions: argon2 0.6 differs from existing tutorials.

Starting point: no prior experience with Rust, and back-end experience limited to JavaScript (Express). It was a pleasant language to use, quick to pick up for the needs of the spike, and it encourages writing clean and explicit code.

---

## POC objectives

### 1. Health route

- **Goal:** `GET /health` returns a 200 with a small JSON body.
- **How it was done:** one async handler returning `Json<Value>`, registered on the `Router` with `.route("/health", get(health))` ([main.rs](poc/src/main.rs)).
- **Result:** OK

### 2. External API call

- **Goal:** a route calls a public third-party API and returns part of its response.
- **How it was done:** `GET /pull` calls `https://jsonplaceholder.typicode.com/todos/1` with `reqwest` (async) and returns the whole JSON response under a `result` key. There is no error handling: both steps (sending the request, reading the body) use `.unwrap()`, so a failure of the external API makes the handler panic instead of returning a `502`.
- **Result:** OK

### 3. Login (no database)

- **Goal:** username / password checked against an in-memory user list, returns a token; a protected route reads it.
- **How it was done:** Axum for the routes, the `argon2` crate for password verification, no extra auth library ([main.rs](poc/src/main.rs)):
  - `POST /login` takes `{"username", "password"}`, looks the user up in a hardcoded in-memory list, verifies the password with Argon2 and returns `{"access_token", "token_type": "bearer"}`, or `401`. The stored password is hashed on each login attempt for a known user;
  - `GET /me` is the protected route: it reads the `Authorization: Bearer <token>` header by hand and returns the username, or `401` if the token is missing or unknown.
- **Result:** With effort

---

## Fit with the specifications

### 1. OpenAPI description + browsable interface

- **Specifications:** the server serves an OpenAPI description of its HTTP API with a browsable interface; it is the contract with the clients.
- **Question:** is the description generated from the code, and is a Swagger / Redoc UI available out of the box?
- **Answer:** not evaluated in the POC.  **Result:** Not evaluated

### 2. Authentication (local, OIDC) and delegated access (OAuth2)

- **Specifications:** local accounts with confirmation, sign-in with an external OIDC provider, OAuth2 access to third-party services.
- **Question:** what does the framework provide, and what library would we add?
- **Answer:** the POC covers local login only: the `argon2` crate was added for password hashing, and the bearer token is read by hand from the request headers. Signed tokens, account confirmation, OIDC and OAuth2 were not evaluated.  **Result:** With effort for a basic local login, OIDC / OAuth2 not evaluated

### 3. Outbound calls to third-party services

- **Specifications:** the engine calls many external APIs (actions, reactions).
- **Question:** is there a good (async) HTTP client, and is concurrency handled well?
- **Answer:** `reqwest` is an async client that works in Axum's async handlers on Tokio. The POC makes a single call per request: behaviour under many concurrent calls was not tested.  **Result:** OK for a single call, concurrency not evaluated

---

## Security

- **Input validation by default:** Axum can check the body against the type declared by the handler before it runs (with a `String` body, sending an object returned `422`). `POST /login` now accepts any JSON value (`Value`) and reads the fields by hand: missing or non-string fields end in `401`. A typed struct (with `serde`) would restore this validation.
- **Auth / token handling (hashing, JWT, expiry):** passwords are verified with Argon2 (default parameters), but they are hardcoded in plain text in the source. **The POC token is the username itself**: anyone who knows a username can access `/me` without a password. This is only acceptable for a prototype. Production needs stored password hashes and signed tokens (e.g. JWT) with an expiry.
- **Known vulnerabilities (CVE, `pip-audit` / `npm audit`), patch responsiveness:** not checked. To run with `cargo audit` on `Cargo.lock`.
- **Added attack surface (transitive dependencies):** 5 direct dependencies; `Cargo.lock` lists about 200 packages (all platforms and optional targets included, so not all are necessarily compiled).

The language also guarantees memory safety in safe code and enforces strict typing. Application security still depends on the developer.

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](../DECISION.md).

| Criterion                       | Score | Comment                                                                                  |
| ------------------------------- |-------|------------------------------------------------------------------------------------------|
| Security                        | 4     | Typed input validation, Argon2 readily available, memory safety; auth to build ourselves |
| OpenAPI / Swagger support       | 3     | Not tested (estimate): External crates exists                                                                   |
| Authentication support          | 3     | Basic local login done by hand                                                           |
| External API calls (async)      | 4     | One async call with reqwest worked                                                       |
| Ease of writing routes          | 5     |                                                                                          |
| Team familiarity                | 0     | Nobody has ever done rust                                                                |
| Docker build                    | 3     | Not tested (estimate): multi-stage build, small image possible; slow builds without dependency caching |
| Tests / CI tooling              | 4     | Not tested (estimate): cargo test, rustfmt, clippy are official tools; CI needs caching |
| Maturity / community / docs     | 4     | Mature crates and docs.rs examples; APIs change between versions                         |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Health route and external call done quickly, with no prior knowledge of Rust | Real learning curve: `Result`, traits, strict types, `async` |
| Detailed compiler messages that guide you to the fix | Compile time noticeably longer than JavaScript (which has none), especially the first build; not measured. It could slow down development, Docker builds and CI |
| Incoming JSON validated against the declared type | The whole team's ability to maintain Rust code is unknown |
| Explicit error handling enforced by the language | Library APIs change between versions (argon2 0.6) |
| A crate for each need of the POC | Not evaluated: database access (`sqlx`, `SeaORM`, `Diesel`), performance, memory usage |

---

## POC

- **Code:** `spikes/backend/rust/`
- **How to run:**

  ```sh
  cd spikes/backend/rust/poc
  cargo run
  ```

  The server listens on <http://localhost:3000>. The routes can be tested manually with Postman.
- **Routes:** `GET /health`, `GET /pull`, `POST /login`, `GET /me`.

  | Test | Request | Expected result |
  | ---- | ------- | --------------- |
  | Health | `GET /health` | `200` `{"status": "ok"}` |
  | External API | `GET /pull` | `200` `{"result": {...}}` (todo #1) |
  | Correct credentials | `POST /login`, body `{"username": "antoine", "password": "12345"}` | `200` `{"access_token": "antoine", "token_type": "bearer"}` |
  | Wrong password | `POST /login`, body `{"username": "antoine", "password": "wrong"}` | `401` `{"error": "invalid credentials"}` |
  | Unknown user | `POST /login`, body `{"username": "nobody", "password": "12345"}` | `401` `{"error": "invalid credentials"}` |
  | Valid token | `GET /me`, header `Authorization: Bearer antoine` | `200` `{"username": "antoine"}` |
  | Missing or unknown token | `GET /me`, no header or `Bearer nobody` | `401` `{"error": "invalid token"}` |

  `POST /login` requests need the `Content-Type: application/json` header.

- **Dead ends encountered:** all related to discovering the language, each solved in a few minutes with the help of the compiler messages.
  - `E0283` *type annotations needed* on `Router`: the router was created but not used, so its state type could not be inferred. Fixed by serving it with `axum::serve(listener, app)`.
  - `E0277` on `?` in a function returning `Json<Value>`: `?` only works in a function returning a `Result` (or `Option`). Replaced with `.unwrap()` or a `match`.
  - `E0308` *expected `&[u8]`, found `String`*: Argon2 expects bytes. Fixed with `.as_bytes()`.
  - Logic bug with no compile error: `.to_string()` on a `Value` keeps the JSON quotes. Fixed with `.as_str()`.
  - Missing imports (`Deserialize`, `StatusCode`): added the `use` statements, with help from rust-analyzer (`Ctrl+.`).
  - `422` *invalid type: map, expected a string*: the body sent was an object while the handler expected a string.
  - `E0277` `Serialize` not implemented for `Response` and `Error`: `reqwest::get` returns a `Result<Response>`, not the data. Fixed by awaiting the request, then `.json()`, with the `Value` type specified.
  - First Postman request was malformed: the parameter was in the URL instead of the body.
