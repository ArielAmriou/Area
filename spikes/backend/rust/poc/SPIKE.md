# [Spike] Rust Backend (Axum) - viability for AREA

| | |
|---|---|
| **Author** | Leroy Antoine |
| **Date** | November 29, 2026 |
| **Code** | `spikes/backend/rust/poc` |
| **Time-box** | 2 h: **completed in 1 h 30 min** |
| **Status** | Done |
| **Recommendation** | Conditional go (final decision after the Django spike) |

---

## 1. Framing

### Question
Can Rust, with the Axum framework, be used to build the AREA application server quickly and cleanly?

### Context
This spike feeds the back-end technology choice document (Milestone 1 - Plan). It will be compared with a Django spike carried out with **the same scope, the same criteria and the same time-box**.

Starting point: no prior experience with Rust. Back-end experience limited to JavaScript (Express).

### Scope
Three goals, without a database:
1. a health route;
2. a call to an external API;
3. a login route with password hashing.

### Acceptance criteria
- [x] `GET /health` returns `200` and `{"status": "ok"}`
- [x] `GET /pull` calls an external API (JSONPlaceholder) and returns its result as JSON
- [x] `POST /login` checks a password hashed with Argon2: `200` if correct, `401` otherwise

> **Scope adjustment:** the initial goal was a login with `username` and `password`. Without a database, it was reduced to checking the password only. The expected body is a JSON string (`"12345"`), not an object. The Django spike will have to apply the same scope so that the comparison remains valid.

---

## 2. Tested stack

| Component | Crate | Version | Role |
|---|---|---|---|
| Language | Rust | 2024 edition | - |
| Web framework | `axum` | 0.8.9 | Routing, extractors, responses |
| Async runtime | `tokio` | 1.54.1 (`full`) | Asynchronous execution, TCP listening |
| HTTP client | `reqwest` | 0.13.5 (`json`) | External API call |
| Hashing | `argon2` | 0.6.0 | Password hashing and verification |
| Serialization | `serde` / `serde_json` | 1.0.229 / 1.0.154 | JSON ↔ Rust type conversion |

---

## 3. Result

### Implemented routes

| Method | Route | Behavior | Response |
|---|---|---|---|
| `GET` | `/health` | Returns the server status | `200` `{"status": "ok"}` |
| `GET` | `/pull` | Calls `https://jsonplaceholder.typicode.com/todos/1` and returns the result | `200` `{"result": {...}}` |
| `POST` | `/login` | Hashes the reference password, then checks the one in the body | `200` `{"message": "logged in"}` or `401` `{"error": "identifiants invalides"}` |

### How to reproduce

Start the server from `spikes/backend/rust/poc`:

```bash
cargo run
```

The server listens on `http://localhost:3000`.

| Test | Request | Expected result |
|---|---|---|
| Health | `GET /health` | `200` |
| External API | `GET /pull` | `200` with the content of todo #1 |
| Correct password | `POST /login`, `Content-Type: application/json`, body `"12345"` | `200` |
| Wrong password | `POST /login`, `Content-Type: application/json`, body `"wrong"` | `401` |
| Invalid body | `POST /login`, `Content-Type: application/json`, body `{"password": "12345"}` | `422` (automatically rejected by Axum) |

---

## 4. Log

| Step | What was done | Difficulties |
|---|---|---|
| Setup | Installed Rust via `rustup`, created the project with `cargo new`, added the dependencies with `cargo add` | None |
| Health route | Created the `Router`, first handler returning JSON | Type inference error on the `Router` (see 5.1) |
| Server startup | Added `#[tokio::main]`, `TcpListener` and `axum::serve` | Understanding `async`/`.await` and `.unwrap()` |
| Login | Argon2 hashing of the reference password, verification of the received password, 200/401 responses | Errors 5.2 to 5.6 |
| External API | GET call with `reqwest`, response decoded into a `Value` | Error 5.7 |
| Manual tests | Checked the routes with Postman | Malformed request on the first try (parameter in the URL instead of the body) |

---

## 5. Difficulties encountered

All the difficulties are related to discovering the language. Each one was solved in a few minutes, relying on the compiler messages.

| # | Error | Cause | Solution | What it shows |
|---|---|---|---|---|
| 5.1 | `E0283`: *type annotations needed* on `Router` | The router was created without being used: the compiler could not infer the type of its state | Started the server with `axum::serve(listener, app)` | All types must be known at compile time, and the compiler infers them from usage |
| 5.2 | `E0277`: `?` not allowed in a function returning `Json<Value>` | `?` only works in a function that returns a `Result` | Replaced with `.unwrap()` or a `match` | Rust forces you to decide explicitly how each error is handled |
| 5.3 | `E0308`: *expected `&[u8]`, found `String`* | Argon2 expects bytes, not text | Converted with `.as_bytes()` | No implicit type conversion, unlike JS |
| 5.4 | Logic bug (no compilation error) | `.to_string()` on a `Value` returns its JSON representation, quotes included | Used `.as_str()` | The compiler does not catch everything: logic errors are still possible |
| 5.5 | Unknown types (`Deserialize`, `StatusCode`) | Missing imports | Added the `use` statements (with help from rust-analyzer using `Ctrl+.`) | Everything must be imported explicitly; the tooling helps a lot |
| 5.6 | `422 Unprocessable Entity`: *invalid type: map, expected a string* | The body sent was an object while the handler expected a string | Sent a JSON string in the body | Incoming JSON is automatically validated against the declared type before reaching the handler |
| 5.7 | `E0277`: `Serialize` not implemented for `Response` and `Error` | `reqwest::get` returns a `Result<Response>`, not the data | Chained `.await.unwrap().json().await.unwrap()`, with the `Value` type specified | Each step (sending, reading the body) is explicit and can fail |

---

## 6. Evaluation

| Criterion | Score | Justification |
|---|---|---|
| Development speed | 5/5 | All three goals were reached in 1 h 30 min out of a 2 h time-box, with no prior knowledge of the language. |
| Learning curve | 4/5 | Seven difficulties in 1 h 30 min, all related to new concepts (`Result`, traits, strict types, `async`). Compiler messages are detailed and guide you to the fix, but getting started takes a real investment. |
| Documentation and ecosystem | 4/5 | There is a mature crate for every need (Axum, reqwest, Argon2, serde), with examples on docs.rs. Watch out: the API changes between versions (Argon2 0.6 differs from existing tutorials). |
| Security | 4/5 | Strict typing, automatic validation of incoming JSON, Argon2 readily available, memory safety guaranteed by the language. Application security still depends on the developer. |
| Robustness and error handling | 4/5 | The language forces you to handle every possible error. In the spike, errors are handled with `.unwrap()`, which would crash a request if the external API did not respond. |
| Compile time | 2/5 | Not measured precisely. Compilation is noticeably longer than with JavaScript, which has none, especially the first one with all the dependencies. |
| Performance | Not evaluated | Not measured in this spike. Rust's reputation on this point remains to be verified by measurement. |

### Developer feedback
A pleasant language to use, quick to pick up for the needs of the spike, with a rich ecosystem. It encourages writing clean and explicit code.

---

## 7. Risks and limitations

- **Compile time:** it slows down the "change → test" loop and could lengthen the Docker build and CI.
- **Error handling in the spike:** the `.unwrap()` calls are acceptable for a prototype, but an external API error currently crashes the request instead of returning a `502`.
- **Simplified login:** the reference password hash is recomputed on every request. In the product, it would be stored in the database and only verified.

---

## 8. What remains unknown

- Database access (options: `sqlx`, `SeaORM`, `Diesel`).
- Actual performance and memory usage.
- Build time in Docker.
- The whole team's ability to maintain Rust code.

---

## 9. Recommendation

**Conditional go.** Rust/Axum is viable for the AREA backend: all three goals were reached within the time-box by a developer new to Rust, with an ecosystem that covers the project's needs and a language that enforces rigorous error handling.

The final decision will be made after the comparison with the Django spike, conducted on the same scope and with the same criteria.

---

## 10. Next steps

1. Carry out the Django spike with the same scope, the same criteria and the same time-box.
2. Measure the compile time and performance of both solutions, so these criteria can be scored on data.
3. Write the back-end comparison document and make the decision.
