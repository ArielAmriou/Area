# CLAUDE.md

Guidance for Claude Code in the AREA repository. Keep this file short, specific and up to date: a stale rule is worse than no rule.

## Project

AREA is an automation platform (like IFTTT / Zapier): users connect third-party services and build workflows of **actions** (triggers) and **reactions**.

- **Application server** (`backend/`): the only component with business logic. Exposes a REST API documented with OpenAPI.
- **Web client** (`frontend/web-area/`) and **mobile client** (`frontend/mobile-area/`): pure UI clients of that API, with no business logic of their own.

## Repository layout

- `backend/`: FastAPI app. Routes are `APIRouter`s in `app/routers/`, registered in `app/main.py` with `app.include_router()`. Tests in `tests/`.
- `frontend/web-area/`: React + Vite app (React Compiler enabled). Code in `src/`.
- `frontend/mobile-area/`: Expo app. Screens and layouts in `src/app/` (Expo Router), other code elsewhere in `src/`. Read `frontend/mobile-area/AGENTS.md` before touching Expo or React Native APIs.
- `docker-compose.yml`: services `db` (PostgreSQL), `backend`, `web`, `mobile`, `proxy` (Caddy, HTTPS, config in `proxy/Caddyfile`). Configuration comes from `.env` (template: `.env.example`).
- `docs/specifications/`: the subject PDFs. They are the source of truth for requirements.
- `docs/adr/`: Architecture Decision Records. Read the relevant ADR before changing a technology choice, and write a new ADR (from `docs/adr/TEMPLATE.md`) for any new architectural decision.
- `docs/SERVICES.md`, `docs/ADDITIONAL_FEATURES.md`: selected services, actions, reactions and extra features.
- `spikes/<area>/DECISION.md`: technology comparisons and decisions. POC code in `spikes/` is throwaway: never import it into the applications.
- `.github/workflows/mirror.yml`: mirrors the repository to the school repository. Do not modify it without asking.

## Stack (decided, see `docs/adr/`)

| Part | Stack | Package manager |
| ---- | ----- | --------------- |
| Server | Python 3.14, FastAPI, Pydantic v2, httpx (`AsyncClient`), Uvicorn, APScheduler 3 | uv |
| Server auth | `fastapi.security`, PyJWT, pwdlib (Argon2), Authlib (OIDC / OAuth2) | |
| Persistence | PostgreSQL 17, SQLAlchemy 2 async + asyncpg, Alembic | |
| Server tooling | pytest, Schemathesis, Ruff, mypy, pip-audit | |
| Web | React 19, TypeScript 6, Vite 8, React Flow (`@xyflow/react`), React Router 7, TanStack Query, React Hook Form + Zod, Tailwind CSS 4 + Untitled UI, react-i18next | Bun |
| Web tooling | Vitest + Testing Library, Playwright, ESLint + Prettier, axe-core | |
| Mobile | React Native 0.88 + Expo SDK 58 (Expo Router), TypeScript 6, React Native Paper, TanStack Query, `expo-secure-store`, `expo-auth-session` | Bun |
| Mobile tooling | Jest (`jest-expo`) + React Native Testing Library, Playwright (E2E on the web build), `expo lint`, `tsc --noEmit` | |
| Shared by clients | openapi-typescript + openapi-fetch (types generated from the server OpenAPI file) | |
| Platform | GitHub, GitHub Actions, GitHub Projects (Kanban), Dependabot, Docker Compose | |

Only part of this stack is installed yet. A library listed here but missing from `pyproject.toml` / `package.json` still needs the user's approval before being added (see "Dependencies and tools").

Hook scheduler: APScheduler 3.x inside the API process, started by the FastAPI lifespan (`app/core/scheduler.py`, [ADR-0009](docs/adr/0009-use-apscheduler-in-api-process-for-hooks.md)). It puts due hooks in an in-memory queue (`app/modules/hooks/hook_queue.py`); there is no `jobs` table. Worker threads in the same process (`app/core/worker.py`) empty it with `run_hook_check()`. Only one API process is supported (see the ADR).

## Commands

Everything: `docker compose up -d` (web on https://localhost and API on https://localhost:8443 through the Caddy proxy, [ADR-0013](docs/adr/0013-use-caddy-reverse-proxy-for-https.md); backend also on http://localhost:8000 for the mobile app, API docs on `/docs`, Expo on :8081, PostgreSQL on :5432). After adding a dependency, `docker compose restart <service>`.

| Task | Backend (`backend/`) | Web (`frontend/web-area/`) | Mobile (`frontend/mobile-area/`) |
| ---- | -------------------- | -------------------------- | -------------------------------- |
| Install | `uv sync` | `bun install` | `bun install` |
| Dev server | `uv run fastapi dev` | `bun run dev` | `bun run start` |
| Lint | `uv run ruff check` | `bun run lint` | `bun run lint` |
| Format | `uv run ruff format` | | |
| Type check | `uv run mypy app` | `bun run build` (`tsc -b` + build) | `bunx tsc --noEmit` |
| Tests | `uv run pytest` | `bun run test` | `bun run test` |
| E2E tests (stack running) | | | `bun run test:e2e` |
| Add a dependency (after approval) | `uv add <pkg>` / `uv add --dev <pkg>` | `bun add <pkg>` | `bunx expo install <pkg>` (never `bun add`) |

- Use `uv` for Python and `bun` / `bunx` for JavaScript. Never use pip, npm, npx, yarn or pnpm.
- Before saying a task is done, run the lint, type check and tests of every part you changed.

## Code conventions

### Server (FastAPI)

- One `APIRouter` per feature in `app/routers/`, registered with `include_router()` in `app/main.py`.
- Type every parameter and request body with Pydantic so it is validated and appears in the OpenAPI schema.
- Use async code end to end: `httpx.AsyncClient` for outbound calls, async SQLAlchemy sessions. Never call blocking libraries (such as `requests`) from a route.
- Every schema change goes through an Alembic migration.
- Models live in `app/models/`; queries live in the module that owns the table, in `app/modules/<module>/repository.py`. Only that module queries its tables: other code calls the functions exported by the module's `__init__.py` (`from app.modules.hooks import get_due_hooks`). Repository functions take the session (`db: Session`) as a parameter; the caller opens and commits the transaction. Link modules through ids (e.g. `user_id`), not joins on another module's tables.
- Hash passwords with Argon2. Encrypt third-party OAuth tokens before storing them.

### Clients (web and mobile)

- TypeScript strict mode. No business logic in the clients: it lives in the server.
- Call the API only through the client generated from the OpenAPI file. Do not hand-write API types.
- Every user-facing string goes through i18n.
- Mobile: never create or edit `ios/` or `android/` by hand (Continuous Native Generation): configure native behavior in `app.json`. Store tokens only in `expo-secure-store`, never in AsyncStorage.

### Security

- Never commit secrets, `.env` files or signing keys. Document every new variable in `.env.example`.
- Never log tokens, passwords or personal data.

## Skills and plugins

Project skills live in `.claude/skills/` (FastAPI, Postgres, React performance, React composition, frontend design, web app testing); the Expo plugin is enabled in `.claude/settings.json`. Each skill starts with "AREA project notes" that adapt it to this stack. If a skill still contradicts this file, this file wins.

## Git workflow

Commit, push or open a pull request only when the user asks.

### Branches

- `<type>/<scope>/<short-name>` created from `dev`, one branch per issue. The type matches the kind of work, like commit types: `feature`, `fix`, `refactor`, `docs`, `chore`, `test`. Examples: `feature/docs/services`, `fix/backend/token-refresh`, `refactor/web/builder-nodes`.
- `dev` is the integration branch. `main` only receives releases through a `dev` → `main` pull request.

### Commits (Conventional Commits)

- Format: `type(scope): description`. The scope is optional when the change spans several parts.
- Types: `feat` (new feature), `fix` (bug fix), `docs` (documentation, ADRs, spikes sheets), `chore` (setup, tooling, dependencies, Docker), `refactor`, `test`.
- Scopes: the part touched, such as `backend`, `web`, `mobile`, `docker`, `docs/adr`, `spike/<topic>`, or a feature name.
- Description: English, lowercase, imperative mood, no final period, says what the commit does. Example: `chore(backend): init backend-area with FastAPI and uv`.
- One logical change per commit.

### Pull requests

- Target `dev`. Title: a short English sentence describing the change (for example `Init backend, web and mobile projects`), not the branch name.
- Body: one or two sentences on what and why, then a bullet list of the main changes (a `## Summary` heading is welcome for longer PRs). Mention risks or follow-ups if any.
- Link the issue(s) the PR closes (`Closes #<n>`), so the card moves on the GitHub Projects board.
- Add the matching labels: `backend`, `frontend`, `web`, `mobile`, `persistence`, `spike`, `documentation`.
- At least one approving review before merging. Never force-push to `dev` or `main`.

## Rules for Claude

### Answer length

- Match the length of the answer to the question: a short question gets a short answer.
- Give a detailed explanation only when the user asks for one.

### Dependencies and tools

- Never add a package, library, tool, CI action or Docker image to the repository without the user's explicit approval. This includes dev dependencies.
- When one is needed, say which one, why, and what it replaces, then wait for approval.

### Attribution

- Never list Claude or any AI as an author or contributor. Do not add `Co-Authored-By` trailers to commits, and do not add "Generated with Claude Code" or similar lines to commits, pull requests, issues or files.

### Official documentation first

- Base every setup, configuration and API usage on the official documentation of the tool or library, for the version used in the project (check `pyproject.toml`, `package.json` and the lockfiles).
- If what you need to do is not documented anywhere, do not do it straight away. First explain:
  1. what you want to do and why it is needed,
  2. why the official documentation does not cover it (undocumented behavior, workaround for a known bug, unusual combination of tools, etc.),
  3. any useful context: risks, alternatives, sources you found.
- Then ask the user for permission before doing it.
