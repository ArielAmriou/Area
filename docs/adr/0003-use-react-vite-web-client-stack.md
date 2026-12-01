# ADR-0003: Use React, TypeScript and Vite as the web client stack

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Ariel Amriou, Pierrick Simon
- **Scope:** frontend (web)

## Context and problem

The AREA web client only handles presentation: the business logic lives on the server ([ADR-0001](0001-use-python-fastapi-backend-stack.md)). The specifications require it to:

- use the server's **OpenAPI description** as the contract, and read the service catalogue from the server, never hard-coded;
- avoid **full-stack frameworks**, which the specifications strongly discourage because they blur the client / server boundary;
- meet **WCAG level AA**, with a committed accessibility audit report;
- support **at least 2 languages** on the whole main flow;
- support local, **OIDC** and **OAuth 2.0** sign-in flows;
- provide a **web-only workflow builder** (trigger, condition with 2 branches, at least 4 reactions, data mapping between nodes), with a justified form;
- build with Docker Compose and pass lint, tests and build in CI.

The team knows JavaScript / TypeScript, HTML and CSS. Nobody had used React or Vue; one of the four developers had used Next.js.

## Decision drivers

Weighted criteria from the spike (weight 1-3):

- Client / server separation (3)
- Accessibility (3)
- Fit for the builder (3)
- OpenAPI contract (3)
- Docker build (3)
- Maturity / community / docs (3)
- Security (2)
- i18n (1)
- Team familiarity (1)

## Considered options

Each candidate had a 2-hour POC: navigation, a `/login` route, and a flow canvas or drag and drop.

### Option 1: React (99 / 110)

- **Pros:** most mature ecosystem. Accessible components built on React Aria (Untitled UI). The React Flow canvas with 2 linked nodes worked. `jsx-a11y` already flagged issues in the POC.
- **Cons:** the POC used the deprecated Create React App: about 1h lost on dependency conflicts, 32 `npm audit` flaws and ~1,500 packages.

### Option 2: Vue (93 / 110)

- **Pros:** fast Vite setup (build < 1s), 0 `npm audit` flaws, ~200 packages. The Vue Flow canvas worked.
- **Cons:** smaller ecosystem. The UI kit's documentation (Bumblevue) was unclear. Nobody on the team knew Vue.

### Option 3: Next.js (84 / 110)

- **Pros:** set up in one command, mature, the same React ecosystem.
- **Cons:** full-stack by default (pages are rendered on the server), which the specifications discourage. Two critical 2025 CVEs on the server side. A Node server is needed in Docker.

Svelte and Angular were not given a POC.

## Decision

We choose **React with TypeScript, built as a single-page app with Vite**, and a **React Flow canvas** for the workflow builder. React wins on accessibility, maturity and familiarity. Vue's only edge, security, came from its tooling rather than the framework, so building React with **Vite instead of Create React App** keeps that advantage.

| Layer | Choice | Why |
| ----- | ------ | --- |
| UI framework | **React 19** | Highest score. |
| Language | **TypeScript** | Type-checks the client against the types generated from the OpenAPI file. |
| Build / dev server | **Vite** (SPA) | Fast, small dependency tree, not full-stack. Create React App is deprecated. |
| Workflow builder | **React Flow** (`@xyflow/react`) canvas | A node graph shows trigger → condition (2 branches) → reactions naturally. A list or wizard handles branches badly. |
| API client | **openapi-typescript + openapi-fetch** | Types generated from the server's OpenAPI file, with a tiny runtime. |
| Data fetching / cache | **TanStack Query** | Caching, loading / error states and invalidation for server data. |
| Auth | **Server-driven flow + httpOnly cookie** | Keeps tokens out of JavaScript. The client only redirects and handles `/auth/callback`. |
| UI kit / CSS | **Tailwind CSS + Untitled UI** (React Aria) | Keyboard, focus and ARIA roles handled for WCAG AA. |
| Dynamic forms | **React Hook Form + Zod** | Forms built at runtime from the service catalogue; input validated before sending. |
| Routing | **React Router** | Used in the POC; the best documented. |
| Global state | **None** (React Context if needed) | Server state lives in TanStack Query. |
| i18n | **react-i18next** | Language switching, plurals and formats. |
| Accessibility audit | **axe-core** (tests) + **Lighthouse** (report) | axe-core runs in CI; Lighthouse produces the committed audit. |
| Tests | **Vitest + Testing Library, Playwright** | Vitest is native to Vite; Playwright covers the main flow end to end. |
| Lint / format | **ESLint (+ `jsx-a11y`) + Prettier** | Accessibility rules in lint. |
| Dependency scanning | **npm audit (CI) + Dependabot** | Same approach as the back end. |
| Production server | **nginx** (multi-stage Dockerfile) | Serves the static build, falling back to `index.html` for client routes. |

## Consequences

### Positive

- A strict client / server boundary: static files served by nginx, all logic behind the OpenAPI contract.
- Accessibility is supported at every level: the components (React Aria), lint (`jsx-a11y`), tests (axe-core) and the audit (Lighthouse).
- The client stays in sync with the API through generated types.

### Negative

- **Builder depth not proven:** only 2 linked nodes were shown. The condition node with 2 branches, 4+ reactions and `{{ node.field }}` data mapping still have to be prototyped.
- **Auth flows and OpenAPI client generation are untested.** They depend on the back end publishing its OpenAPI file and auth routes early.
- No accessibility audit was run on any POC.
- Nobody on the team has shipped a React app. The React POC also lost time on version conflicts, so start from a clean Vite template with pinned versions and a lockfile.

### Neutral

- Many layers (forms, data fetching, i18n, tests) were chosen from documentation, not tested in a POC.
- Svelte and Angular were not evaluated.

## Links

- Evidence: [spikes/frontend/web/DECISION.md](../../spikes/frontend/web/DECISION.md), [React sheet](../../spikes/frontend/web/framework-react/SPIKE.md), [Vue sheet](../../spikes/frontend/web/framework-vue/SPIKE.md), [Next.js sheet](../../spikes/frontend/web/framework-nextjs/SPIKE.md)
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0002](0002-use-postgresql-persistence-stack.md)
