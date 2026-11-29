# [Spike] Django Backend - viability for AREA

| | |
|---|---|
| **Author** | Leroy Antoine |
| **Date** | November 29, 2026 |
| **Code** | `spikes/backend/django/poc` |
| **Time-box** | 2 h: **completed in about 1 h 15 min** |
| **Status** | Done |
| **Recommendation** | Conditional go (final decision in the back-end comparison document) |

---

## 1. Framing

### Question
Can Django be used to build the AREA application server quickly and cleanly?

### Context
This spike feeds the back-end technology choice document (Milestone 1 - Plan). It is compared with the Rust (Axum) spike, carried out with **the same scope, the same criteria and the same time-box**.

Starting point: no prior experience with Django. Back-end experience limited to JavaScript (Express), then to the Rust spike done just before.

### Scope
Three goals, without a database:
1. a health route;
2. a call to an external API;
3. a login route with password hashing.

The project uses Django alone, without a dedicated API layer (Django REST Framework or Django Ninja), to stay as close as possible to the scope of the Rust spike.

### Acceptance criteria
- [x] `GET /health` returns `200` and `{"status": "ok"}`
- [x] `GET /fetch` calls an external API and returns its result as JSON
- [x] `POST /login` checks a hashed password: `200` if correct, `401` otherwise

> **Differences from the Rust spike:**
> - The external API called is `https://api.github.com/events`, not JSONPlaceholder. The goal (calling an API and returning its result) remains the same.
> - Hashing uses **Argon2**, as in the Rust spike. It is not Django's default algorithm (PBKDF2): it requires the `argon2-cffi` package and the `PASSWORD_HASHERS` setting.

---

## 2. Tested stack

| Component | Package | Version | Role |
|---|---|---|---|
| Language | Python | 3.12 | - |
| Web framework | `django` | 6.1.3 | Routing, views, JSON responses, password hashing |
| Password hashing | `argon2-cffi` | 25.1.0 | Argon2 algorithm used by Django's hashers |
| HTTP client | `requests` | 2.34.2 | External API call |
| JSON decoding | `json` (standard library) | - | Reading the request body |

---

## 3. Result

### Project structure

| File | Role |
|---|---|
| `manage.py` | Command-line entry point (generated, unmodified) |
| `config/settings.py` | Project configuration |
| `config/urls.py` | Main routes, which include those of the `api` app |
| `api/urls.py` | App routes |
| `api/views.py` | Views (handlers) for the three routes |

### Implemented routes

| Method | Route | Behavior | Response |
|---|---|---|---|
| `GET` | `/health` | Returns the server status | `200` `{"status": "ok"}` |
| `GET` | `/fetch` | Calls `https://api.github.com/events` and returns the result | `200` `{"response": [...]}` |
| `POST` | `/login` | Hashes the reference password, then checks the one in the body | `200` `{"status": "logged in"}` or `401` `{"status": "wrong password"}` |

### How to reproduce

From `spikes/backend/django/poc`, with the virtual environment activated:

```bash
pip install -r requirements.txt
python manage.py runserver
```

The server listens on `http://localhost:8000`. The warning about unapplied migrations can be ignored: the spike does not use a database.

| Test | Request | Expected result |
|---|---|---|
| Health | `GET /health` | `200` |
| External API | `GET /fetch` | `200` with the list of GitHub events |
| Correct password | `POST /login`, `Content-Type: application/json`, body `"12345"` | `200` |
| Wrong password | `POST /login`, `Content-Type: application/json`, body `"wrong"` | `401` |

---

## 4. Log

| Step | What was done | Difficulties |
|---|---|---|
| Setup | Created a virtual environment, installed Django with `pip` | None |
| Project creation | `django-admin startproject`, then `startapp api` | Understanding the project / app / `manage.py` structure (see 5.1) |
| Routes | Declared the routes in `config/urls.py` and `api/urls.py` | None |
| Health route | View returning a `JsonResponse` | None |
| Login | Hashing with `make_password`, checking with `check_password` | Difficulties 5.2 to 5.7 |
| External API | GET call with `requests`, result returned | None |
| Manual tests | Checked the routes with Postman | None |

---

## 5. Difficulties encountered

| # | Difficulty | Cause | Solution | What it shows |
|---|---|---|---|---|
| 5.1 | Where should the code go? | Django generates an imposed structure (project, apps, `manage.py`, `views.py`, `urls.py`) with no main file to write yourself | Views in `api/views.py`, routes in the `urls.py` files | A confusing structure at first, but the same from one Django project to another |
| 5.2 | Authentication documentation hard to use | The authentication page describes the full system (`User` model, sessions), which requires a database | Used the password management page (`make_password`, `check_password`) | Very thorough but dense documentation, hard for a beginner to skim |
| 5.3 | `403 Forbidden`: *CSRF verification failed* | CSRF protection, enabled by default, blocks POST requests that do not come from an HTML form | `@csrf_exempt` decorator on the login view | Security enabled by default, designed for a website rather than an API |
| 5.4 | Login always fails | The whole `request` object was passed to `make_password` instead of the password | Read the password from the request body | `request` contains the whole request; you have to extract the data yourself |
| 5.5 | Login always fails | The received password was hashed before being passed to `check_password`, which expects the plain-text password | Passed the plain-text password to `check_password` | Same salted hashing misunderstanding as in Rust |
| 5.6 | Login always fails | `str(request.body)` returns the Python representation of the bytes (`b'"12345"'`), not their content | Decoded with `json.loads(request.body)` | No error is reported: the bug only shows at runtime |
| 5.7 | A wrong password returns `200` | The status was not specified in the failure response | Added `status=401` | The default status is 200 and nothing flags the omission |

---

## 6. Evaluation

| Criterion | Score | Justification |
|---|---|---|
| Development speed | 5/5 | All three goals were reached in about 1 h 15 min out of a 2 h time-box, with no prior knowledge of Django. |
| Learning curve | 3/5 | Seven difficulties, mostly related to the framework's imposed structure and the login logic. Python syntax is accessible, but logic errors are only detected at runtime. |
| Documentation and ecosystem | 3/5 | Very rich ecosystem: hashing, authentication and CSRF protection are built into the framework. Documentation is thorough but dense, hard for a beginner to use quickly. |
| Security | 4/5 | Built-in password hashing, CSRF protection enabled by default, full authentication system available. However, the request body is not validated automatically. |
| Robustness and error handling | 2/5 | Nothing forces you to handle errors: invalid JSON or an unavailable external API cause a 500 error. Type annotations are optional and not checked at runtime. |
| Compile time | 5/5 | No compilation. The server reloads automatically on every change. |
| Performance | Not evaluated | Not measured in this spike. |

---

## 7. Risks and limitations

- **No error handling in the spike:** a body that is not valid JSON, or an unavailable external API, causes a 500 error.
- **No timeout on the external call:** `requests` applies none by default. If the API does not respond, the request waits indefinitely.
- **CSRF protection disabled** on the login view. Acceptable for a token-based API, but must be addressed explicitly in the project.
- **Manual body validation:** the body type is not checked. A JSON object instead of a string is not rejected cleanly.
- **Simplified login:** the reference password hash is recomputed on every request, as in the Rust spike.
- **Development configuration:** the `SECRET_KEY` is written in plain text in `settings.py` and `DEBUG` is enabled. Both will have to be managed with environment variables in the project.

---

## 8. What remains unknown

- Which API layer to choose: Django REST Framework or Django Ninja.
- Using the built-in authentication system (`User` model, `authenticate()`) with tokens rather than sessions, which the mobile client requires.
- The ability to run background tasks for the hooks (Celery, asynchronous tasks).
- Actual performance and memory usage.
- Build time in Docker.

---

## 9. Recommendation

**Conditional go.** Django is viable for the AREA backend: all three goals were reached faster than with Rust, without compilation, and the framework includes many building blocks useful to the project (hashing, authentication, CSRF protection). On the other hand, it imposes a structure to learn and leaves error handling and input validation up to the developer.

The final decision will be made in the back-end comparison document, based on this spike and the Rust spike.

---

## 10. Next steps

1. Write the back-end comparison document based on both spikes.
2. Measure the performance of both solutions, so this criterion can be scored on data.
3. If Django is chosen, evaluate Django REST Framework and Django Ninja.
