# AREA — Evidence of progress at milestone 2 (MVP)

> The subject asks, at the MVP, for *"observable progress on at least one third of the selected catalogue points"* and for features *"sufficiently advanced to be observed and demonstrated"* ([`area-project.pdf`](specifications/area-project.pdf), milestone 2).
> This document says, for each selected feature ([ADDITIONAL_FEATURES.md](ADDITIONAL_FEATURES.md)), what can be observed **today**, how to check it, what is missing, and why we think we can deliver the rest.
> Every claim points to a file, a test or a command. Where something is not done, it says so. State of the repository on 2026-12-14.

---

## 1. Summary

| Feature       | Points | Where we are | Observable today |
| ------------- | ------ | ------------ | ---------------- |
| ENG-ADR       | 1      | Started      | 15 ADRs with context, options, decision, consequences, status and date. |
| SYS-HEALTH    | 1      | Started      | `GET /health` reports the database and answers `503` when it is down. |
| SYS-SECRETS   | 1      | Started      | `.env.example` exists, and the CI starts the full stack from a copy of it. |
| ENG-ADMIN     | 2      | Started      | A superuser role protects the admin routes; a normal user gets `403`. |
| SYS-OBS       | 3      | Foundations  | The `workflows_archive` table exists. Nothing writes it yet. |
| ENG-ASYNC     | 3      | Foundations  | Hooks are checked by worker threads outside the requests, but in memory and in the API process. |
| AI-NODE       | 3      | Foundations  | The registry and the placeholders an AI node would plug into. |
| SEC-CRYPTO    | 2      | Not started  | Nothing: no third party token is stored yet. |

- **Started**: at least one acceptance criterion can be shown now.
- **Foundations**: code the feature will build on exists, but no criterion can be shown yet.
- **Not started**: nothing to show.

**Points with something observable today: 5 of 16 (31 %)**, a little under one third (5.3). The next step that moves this the most is SYS-OBS (3 points): writing the run records, which the workflow history issues already plan. With it, the count would be 8 of 16.

---

## 2. Feature by feature

### ENG-ADR — Architecture decision records (1 point)

| | |
| - | - |
| Observable today | 15 records (`docs/adr/0000` to `0014`) from one template (`docs/adr/TEMPLATE.md`): context, decision drivers, considered options, decision, consequences, links. Each has a status and a date. The workflow engine is covered by ADR-0010, 0011, 0012 and 0014. The index is [`docs/adr/README.md`](adr/README.md). |
| How to check | `ls docs/adr` · `grep -h "Status:\|Date:" docs/adr/00*.md` |
| Missing | 6 of the 15 are still `Proposed` and must be reviewed and accepted. We have not checked that every record says why it deserved a record, nor that every rejected option is judged for this project. No record is superseded yet. Each member still has to prepare an account of a rejected option. |
| Why we can deliver | The work is a review of existing text, plus one new ADR per open decision (see section 3). |

### SYS-HEALTH — Health checks (1 point)

| | |
| - | - |
| Observable today | `GET /health` runs `SELECT 1` and returns `{"status": "ok", "database": "ok"}`, or `503` with `{"status": "error", "database": "unreachable"}`. It returns no secret, connection string or stack trace. Code: `backend/app/modules/health/router.py`. Tests: `backend/tests/modules/health/test_health.py` (database mocked). The CI calls it on the running stack (`.github/workflows/build.yml`). |
| How to check | `curl -k https://localhost:8443/health` · then `docker compose stop db` and call it again: the answer is `503` and names the database. |
| Missing | An entry for whatever runs the hooks (scheduler and workers), one per third party authentication provider (none exists yet), a one-second limit on each check, and a live test with the real database stopped. |
| Why we can deliver | The route and its failure path exist. The scheduler and workers are objects in the same process (`app/core/scheduler.py`, `app/core/worker.py`), so reading their state is small work. |

### SYS-SECRETS — Secrets management (1 point)

| | |
| - | - |
| Observable today | `.env.example` is the template, and the `.env` of the application is not committed. The CI job in `.github/workflows/build.yml` copies `.env.example` to `.env` and starts the whole stack with `docker compose up -d`, then calls the services: this is the "fresh clone starts a product" check, run on every contribution. Secrets such as the Discord webhook URL are read from the environment (`backend/app/core/config.py`). |
| How to check | `git ls-files \| grep -E "(^\|/)\.env"`. See the "Create .env" step of the CI job. |
| Missing | **A tracked `.env` file**: `spikes/persistence/mongodb/poc/.env` (credentials of the MongoDB spike) is committed, which `CLAUDE.md` forbids and which a secret scan will report. It has to be removed from the repository and, if its values were ever used elsewhere, documented as revoked. Secret scanning of the current content and of the history. A review that `.env.example` describes every variable. A grep of the logs of a full run for secret values. |
| Why we can deliver | The template and the CI already work. The open point is the scanner: a new tool needs the team's approval (`CLAUDE.md`). |

### ENG-ADMIN — Administration area (2 points)

| | |
| - | - |
| Observable today | `User.is_superuser` and the `CurrentSuperuser` dependency (`backend/app/dependencies.py`) protect `GET /users/` and `DELETE /users/{id}`. A normal user gets `403 "Admin privileges required"`. `User.is_active = false` already stops the login and the token check (`auth/router.py`, `dependencies.py`). |
| How to check | `uv run pytest tests/test_users.py -k "forbidden"` (in `backend/`). |
| Missing | The route that disables a user, disabling a service (and hooks that then stop triggering), inspecting a user's workflows without their tokens, the audit table, and the link to the execution records. |
| Why we can deliver | The role, the dependency and the account flag exist. Each missing piece is one route or one small table on top of them. |

### SYS-OBS — Observability (3 points)

| | |
| - | - |
| Observable today | The model `WorkflowArchive` (`backend/app/models/workflow.py`) has `workflow_id`, `status` (`running`, `success`, `failed`, `dead`), `start_at` and `end_at`. Nothing writes to it yet: it is only deleted with its workflow. The workflow history is planned in open issues. |
| How to check | `grep -n "WorkflowArchive" -r backend/app` |
| Missing | Everything in the criteria: the run record with per-node inputs and outputs, its protection against rewrites, the metrics over HTTP, the provisioned dashboard, the statistics view in the web client. |
| Why we can deliver | `run_workflow` is the single place where a run starts and ends (`backend/app/modules/workflows/service.py`), so one write there feeds the history, the metrics and the web views from one store. The risk is the dashboard and the metrics format: a library or a Docker image may be needed, which needs the team's approval. |

### ENG-ASYNC — Asynchronous execution (3 points)

| | |
| - | - |
| Observable today | Workflows already run **outside the request**: APScheduler puts due hooks in a queue and worker threads run them (`backend/app/core/scheduler.py`, `backend/app/core/worker.py`, `backend/app/modules/hooks/`). |
| How to check | Read [ADR-0009](adr/0009-use-apscheduler-in-api-process-for-hooks.md). |
| Missing | The criteria ask for a **broker or job queue**, a **worker separate from the API server** that survives a stop without losing work, and worker capacity set by configuration. Today the queue is in memory and the workers are in the API process, so queued work is lost when the process stops. |
| Why we can deliver, and the risk | The split between detecting (`hooks`) and running (`workflows`) is already in the code, so the unit that goes into a queue is clear. **This feature contradicts ADR-0009**, which chose the in-process design on purpose: delivering it means a new ADR that supersedes it, a broker (a new dependency or image, to approve), and a worker container. It is the largest risk of the selection. |

### AI-NODE — Autonomous AI node (3 points)

| | |
| - | - |
| Observable today | A new kind of node is added to the registry like any REAction ([ADR-0010](adr/0010-dispatch-reactions-through-an-explicit-registry.md)), and gets and gives data with the placeholders `{{previous.name}}` ([ADR-0011](adr/0011-link-the-output-of-a-node-to-the-input-of-the-next.md)). The condition node `logic.if` ([ADR-0014](adr/0014-stop-a-workflow-with-a-condition-node.md)) shows that a node which is not a third party service fits the same registry. |
| How to check | `GET /reactions` lists the registry; `backend/tests/modules/connectors/test_registry.py`. |
| Missing | The model abstraction with a real and a deterministic implementation, the cost controls, the cache, the dry run, the two use cases, and the declared published keys. No AI code exists yet. |
| Why we can deliver | The integration point is the registry, which is tested and documented. The deterministic implementation lets us test without a provider. |

### SEC-CRYPTO — Encryption at rest (2 points)

| | |
| - | - |
| Observable today | Nothing yet. Passwords are stored as Argon2 hashes (not reversible). No third party token is stored, because no OAuth2 service is connected yet. |
| Missing | Everything: the encryption of tokens with an authenticated cipher, the key outside the repository, the rotation, the tamper check, and the proof that no token is logged. |
| Why we can deliver, and the risk | It is a single module applied where tokens are written and read. It **depends on the first OAuth2 service**: until then there is no token to encrypt. The cipher library may be a new dependency, to approve. |

---

## 3. Open decisions that block part of the work

| Decision | Blocks | Needs |
| -------- | ------ | ----- |
| Broker or job queue, separate worker | ENG-ASYNC | A spike, an ADR superseding ADR-0009, approval of a new dependency or image. |
| Metrics format and dashboard tool | SYS-OBS | An ADR, approval of a library and/or a Docker image. |
| Cipher and key handling | SEC-CRYPTO | An ADR, approval of a library if it is not already installed. |
| Secret scanner | SYS-SECRETS | Approval of a tool or CI action. |
| First OAuth2 service | SEC-CRYPTO, parts of SYS-HEALTH | OAuth2 flow and token storage. |

## 4. What is not proven yet

- The database failure of `GET /health` is tested with a mocked session. The live demo with the real container stopped has not been recorded.
- No acceptance criterion of SYS-OBS, SEC-CRYPTO, AI-NODE or ENG-ASYNC can be shown yet.
