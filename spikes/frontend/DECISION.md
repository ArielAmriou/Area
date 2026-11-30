# [Spike][Front] Web client stack selection — Decision

> This spike settles **the whole front-end stack** (every layer) and ends with **a decision**, not production code. The POC is limited to **2 hours**.
> Each evaluated technology has its own directory `<layer>-<technology>/` (e.g. `framework-react/`), containing its sheet `SPIKE.md` made from [TEMPLATE.md](TEMPLATE.md), and its POC code in `poc/`.
> This document feeds the Milestone 1 deliverable: the front-end *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).

---

## 0. Metadata

| Field            | Value                                                        |
| ---------------- | ------------------------------------------------------------ |
| Owner            | @Ariel Amriou                                                |
| POC timebox      | **2h** per candidate                                         |
| Date             | `2026-11-30`   |
| Status           | Done                         |
| Issue / ticket   | #29 (parent: #19)                                            |

---

## 1. Question

**Which technical stack should we use for the AREA web client, layer by layer?**

---

## 2. Context

### 2.1 Specifications requirements that constrain the web front-end

> Source: `docs/specifications/area-project.pdf`.

- [x] **Presentation only**: business logic and rules live on the server; the client only displays and interacts.
- [x] **OpenAPI contract**: the server serves an OpenAPI description of its API (with a browsable interface), which is the contract between clients and server, error responses included.
- [x] **Full-stack frameworks strongly discouraged**: a single codebase blurs the client / server boundary and makes splitting work between members harder.
- [x] **Common browsers** supported.
- [x] **WCAG level AA** + a committed **accessibility audit report** (what was measured, with which tool, on which screens, what was fixed or left unfixed and why).
- [x] **At least 2 languages** on the whole main flow, from sign-up to the creation of an AREA.
- [x] **Responsive, visually consistent, intuitive** (expected at Final).
- [x] **Authentication**: local account (username / password) with account confirmation, sign-in through an external provider using **OIDC**, subscription to third-party services through their authorization mechanism (commonly **OAuth 2.0**).
- [x] **Web-only workflow builder**: editing nodes (trigger, condition with 2 branches, at least 4 reactions) and data mapping between nodes (`{{ trigger.subject }}`, `{{ node_2.file_id }}`). Free form but **justified**: canvas, list of steps, wizard…
- [x] **Service discovery**: the catalogue (services, actions, reactions, parameters) is read from a server endpoint, **never hard-coded** in the client.
- [x] **Docker Compose**: the whole product builds and runs reproducibly; the web client must be reachable locally (container layout is up to the group).
- [x] **CI**: lint, tests and build on every contribution, with failures visible on the contribution.

### 2.2 Selected additional features that affect the web client

> To be completed once the group has selected its additional features. None of the candidates below would be blocked by any of them: they are all plain screens calling the API.

- [ ] AI-REVIEW: list of pending reviews and approve / reject from the web
- [ ] ENG-ADMIN: administration area
- [ ] ENG-TEMPLATES: export / import of AREAs from the web
- [ ] SEC-AUTH: authentication hardening (replayed callbacks, etc.)
- [ ] SEC-DEPS: dependency scanning of both clients
- [ ] SEC-GDPR: user data export from the web
- [ ] SYS-OBS: execution / metrics views in the web client
- [ ] Other: ...

### 2.3 Team

- **Technologies already known:** JavaScript / TypeScript basics, HTML / CSS. Everyone had heard of React, nobody had used it; one of the four devs had used Next.js.
- **What we don't know:** React, Vue, Next.js and their ecosystems (routing, UI kits, flow libraries), OIDC / OAuth2 flows from a web client, WCAG auditing.

---

## 3. Out of scope

- Actual feature implementation
- Design / mock-ups
- Mobile client (separate template)
- Svelte and Angular: not given a POC within the timebox (see §4)
- Real auth flows, OpenAPI client generation and accessibility audits: assessed from documentation only

---

## 4. Layers and evaluation level

> - **POC**: 2-3 structuring layers, hard to change later or specific to these specifications. One sheet per candidate, with exploratory code.
> - **Docs**: secondary layers, compared from documentation.
> - **Default**: tooling, default choice without comparison, simply justified.

| Layer                          | Candidates (suggested)                                                    | Level  | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | ------------------------------------------------------------------------- | ------ | ------ | -------- | ---------------- | ------------------ |
| UI framework                   | React, Vue, Next.js, Svelte, Angular                                      | POC    | [React](framework-react/SPIKE.md), [Vue](framework-vue/SPIKE.md), [Next.js](framework-nextjs/SPIKE.md) | **React** | Highest weighted score (React 99, Vue 93, Next.js 84 / 110), driven by maturity, ecosystem and accessible component libraries (§5.2). | Vue: smaller ecosystem, unclear docs. Next.js: full-stack, discouraged. Svelte / Angular: not tested. |
| Language                       | TypeScript, JavaScript                                                    | Default | All sheets | **TypeScript** | Required to use the types generated from the OpenAPI file (also the default in the Next.js POC); in the Vue POC, the type check (`vue-tsc`) already caught errors at build time. | JavaScript: API contract not type-checked. |
| Workflow builder               | React Flow / Vue Flow / Svelte Flow (canvas), hand-made list of steps, wizard | POC | All sheets (§4) | **Canvas with React Flow (`@xyflow/react`)** | A node graph naturally shows the trigger → condition (2 branches) → reactions structure; the canvas with 2 linked nodes worked in the React and Vue POCs. | List / wizard: awkward for branches. Hand-made drag and drop: too much to rebuild. |
| API client (from OpenAPI)      | openapi-typescript + openapi-fetch, Orval, OpenAPI Generator              | Docs   | — | **openapi-typescript + openapi-fetch** | Types generated from the server's OpenAPI file, tiny runtime, framework-agnostic. | Orval / OpenAPI Generator: too much generated code. |
| Build / dev server             | Vite (SPA), Angular CLI — warning: Next.js / Nuxt / SvelteKit = full-stack, discouraged | Docs | All sheets | **Vite (SPA)** | The Vue POC showed it: build < 1s, ~200 packages, 0 `npm audit` flaws. | CRA: deprecated, 32 audit flaws. Next.js: full-stack. |
| Auth (OIDC + OAuth2 services)  | Server-driven flow + httpOnly cookie, oidc-client-ts on the client        | Docs   | All sheets (§5) | **Server-driven flow + httpOnly cookie** | Keeps tokens out of JavaScript and logic on the server; the client only redirects and handles an `/auth/callback` route. | `oidc-client-ts`: tokens readable by JS. Auth.js: auth in the front-end. |
| UI kit / CSS                   | Tailwind + shadcn/ui (Radix), MUI, Mantine, Chakra                        | Docs   | React sheet | **Tailwind + Untitled UI (React Aria)** | Used in the POC; built on React Aria, which handles keyboard, focus and ARIA roles (WCAG AA). | MDB: duplicate. MUI / Mantine / Chakra: not needed. |
| Dynamic forms                  | React Hook Form, TanStack Form, JSON Forms + Zod / Yup                    | Docs   | — | **React Hook Form + Zod** | Forms built at runtime from the service catalogue JSON; Zod schemas validate user input before sending. | JSON Forms: too heavy. TanStack Form: younger. |
| Data fetching / cache          | TanStack Query, SWR, hand-made `fetch`                                    | Docs   | — | **TanStack Query** | Caching, loading / error states and invalidation for server data, on top of openapi-fetch. | SWR: fewer features. Hand-made: reinventing it. |
| Routing                        | React Router, TanStack Router, Vue Router, Next.js App Router             | Docs   | React, Next.js sheets | **React Router** | Used in the POC, most documented. | TanStack Router: not needed. App Router: Next.js only. |
| Global state                   | Context, Zustand, Redux Toolkit, Pinia, none                              | Docs   | — | **None (React Context if needed)** | Server state lives in TanStack Query; the rest (session, language) fits in Context. | Zustand / Redux Toolkit: not needed. |
| i18n                           | react-i18next, FormatJS, Lingui, vue-i18n                                 | Docs   | React, Next.js sheets | **react-i18next** | Most used, handles language switching, plurals and formats. | FormatJS / Lingui: smaller. next-intl: Next.js only. |
| Accessibility audit            | axe-core, Lighthouse, Pa11y                                               | Default | React, Next.js sheets | **axe-core (in tests) + Lighthouse (report)** | axe-core runs in CI; Lighthouse produces the reports for the committed audit. | — |
| Tests                          | Vitest + Testing Library, Playwright                                      | Default | — | **Vitest + Testing Library, Playwright** | Vitest is native to Vite; Playwright covers the main flow end to end. | — |
| Lint / format                  | ESLint + Prettier, Biome                                                  | Default | React, Next.js sheets | **ESLint (+ `jsx-a11y`) + Prettier** | `jsx-a11y` already flagged issues in the POC. | Biome: weaker a11y rules. |
| Dependency scanning            | npm audit, Dependabot, OSV-Scanner                                        | Default | All sheets | **npm audit in CI + Dependabot** | Already used in all sheets; Dependabot is free on GitHub. | — |
| Production server (Docker)     | nginx, Caddy                                                              | Default | All sheets | **nginx (multi-stage Dockerfile)** | Serves the static build, with a fallback to `index.html` for client-side routes. | Caddy: less known. Node server: not needed. |

---

## 5. Comparison

### 5.1 Criteria weights

> Weights from 1 to 3, used in the sheets.

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        | 2       |
| Client / server separation      | 3       |
| Accessibility                   | 3       |
| i18n                            | 1       |
| Fit for the builder             | 3       |
| OpenAPI contract                | 3       |
| Team familiarity                | 1       |
| Docker build                    | 3       |
| Maturity / community / docs     | 3       |

### 5.2 Grid for structuring layers

> Score from the sheets (/5) × weight. Maximum: 22 × 5 = **110**.

**Layer: UI framework** (the workflow builder is evaluated in the same grid: all three scored 4/5 and the flow library follows the framework choice)

| Criterion (weight)                 | React           | Vue             | Next.js         |
| ---------------------------------- | --------------- | --------------- | --------------- |
| Security (2)                       | 4 × 2 = 8       | 5 × 2 = 10      | 3 × 2 = 6       |
| Client / server separation (3)     | 5 × 3 = 15      | 5 × 3 = 15      | 2 × 3 = 6       |
| Accessibility (3)                  | 4 × 3 = 12      | 3 × 3 = 9       | 4 × 3 = 12      |
| i18n (1)                           | 5 × 1 = 5       | 5 × 1 = 5       | 4 × 1 = 4       |
| Fit for the builder (3)            | 4 × 3 = 12      | 4 × 3 = 12      | 4 × 3 = 12      |
| OpenAPI contract (3)               | 5 × 3 = 15      | 5 × 3 = 15      | 5 × 3 = 15      |
| Team familiarity (1)               | 2 × 1 = 2       | 0 × 1 = 0       | 2 × 1 = 2       |
| Docker build (3)                   | 5 × 3 = 15      | 5 × 3 = 15      | 4 × 3 = 12      |
| Maturity / community / docs (3)    | 5 × 3 = 15      | 4 × 3 = 12      | 5 × 3 = 15      |
| **Total**                          | **99 / 110**    | **93 / 110**    | **84 / 110**    |

**Reading the grid:**

- The 6-point gap comes from **accessibility (+3)**, **maturity (+3)** and **familiarity (+2)** for React, against **security (+2)** for Vue.
- Removing team familiarity entirely (the least objective criterion) still gives React 97, Vue 93, Next.js 82: the ranking does not depend on it.
- Next.js is React plus a server layer: it matches React on accessibility, builder, OpenAPI and maturity, and loses on everything that the server layer touches: **client / server separation (−9)**, **security (−2)**, **Docker (−3)** and **i18n (−1)**. Its weakest point is exactly the one the specifications warn about.
- Vue's security advantage came from **the tooling, not the framework**: its POC used Vite (0 flaws, ~200 packages), React's used the deprecated Create React App (32 flaws, ~1,500 packages). Both frameworks escape output by default. Choosing **React with Vite** keeps React's strengths and removes most of that gap.

---

## 6. Acceptance criteria

- [x] Every layer in §4 has a selected technology (or "none", justified)
- [x] "POC" layers have one sheet per candidate and a grid (§5.2)
- [x] Security is one of the criteria in every sheet
- [ ] At least one POC proves the risky points in practice — partially: the flow canvas works (React, Vue) and drag and drop works (Next.js), but conditions with 2 branches, data mapping and auth flows were not tried (see §8.3)
- [x] Remaining risks and unknowns are listed
- [ ] Follow-up tickets are created and linked
- [ ] Results shared with the team (daily / meeting / PR of this file)

---

## 7. Log

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
| 2026-11-28 | React project setup with Create React App | **Dead end**: dependency version conflicts, about 1h lost just to set up the project. |
| 2026-11-28 | Tailwind v4 with Create React App | **Dead end**: not applied by CRA; fixed with craco. |
| 2026-11-28 | Untitled UI header navigation, React Flow canvas with 2 linked nodes, `/login` page with React Router | Works. Build: 15s, JS 270 kB / CSS 19 kB gzipped. `jsx-a11y` warnings already reported. |
| 2026-11-28 | `npm audit` on the React POC | 32 flaws (none critical), all in CRA build tooling; ~1,500 packages. Two UI kits installed (Untitled UI + MDB). |
| 2026-11-29 | Vue + TypeScript project with Vite and Bun | Fast and simple setup; build < 1s, JS 133 kB / CSS 7 kB gzipped. |
| 2026-11-29 | Bumblevue menu bar wired to Vue Router | **Dead end**: many issues, the Bumblevue docs are unclear. |
| 2026-11-29 | Vue Flow canvas with 2 linked nodes, `/login` route | Works. `bun run build` fails at the type check (2 unused imports in `Home.vue`). |
| 2026-11-29 | `npm audit` on the Vue POC | 0 flaws, ~200 packages. `vue-auth` and Vuex installed but unused. |
| 2026-11-29 | Next.js 16 project with `create-next-app` (TypeScript, Tailwind, ESLint) | Set up in one command, no dependency conflicts. Build ~3s, JS 173 kB / CSS 2 kB gzipped. |
| 2026-11-29 | Next.js routes `/`, `/test`, dynamic `/[id]` with Prev / Next buttons | Works; `/[id]` is rendered on the server by default (full-stack behaviour). |
| 2026-11-29 | Hand-made drag and drop of the Next.js buttons (pointer events) | **Dead end**: a click at the end of a drag also triggered navigation; fixed by ignoring clicks after a move of more than 3 px. |
| 2026-11-29 | `npm audit` on the Next.js POC | 0 flaws, ~290 packages; but 2 critical 2025 CVEs on the Next.js / RSC server side. |
| 2026-11-30 | Weighted comparison (§5.2) | React 99, Vue 93, Next.js 84 / 110 → React, with Vite instead of CRA. |

---

## 8. Results

### 8.1 Summary (3-5 lines)

Three candidates got a 2-hour POC: React, Vue and Next.js. All three escape output by default and can drive a flow canvas, but Next.js is full-stack by default, which the specifications strongly discourage, and comes last (**84 / 110**). React wins the weighted grid (**99 vs 93 for Vue**) thanks to its maturity, its accessible component libraries (React Aria) and slightly better team familiarity. Vue's only edge, security, came from its tooling: we keep that lesson by building React with **Vite instead of Create React App**. The workflow builder will be a **React Flow canvas**.

### 8.2 Selected stack

> Versions are those observed in the POCs; layers not used in the POCs take the latest stable version at project init.

| Layer                     | Technology                                   | Version |
| ------------------------- | -------------------------------------------- | ------- |
| UI framework              | React                                        | 19.x |
| Language                  | TypeScript                                   | 6.x |
| Workflow builder          | React Flow (`@xyflow/react`)                 | 13.x |
| API client                | openapi-typescript + openapi-fetch           | latest at init |
| Build / dev server        | Vite                                   | 8.x |
| Auth                      | OAuth2 + httpOnly cookie | — |
| UI kit / CSS              | Tailwind CSS + Untitled UI | Tailwind 4.x |
| Dynamic forms             | React Hook Form + Zod                        | latest at init |
| Data fetching / cache     | TanStack Query                               | latest at init |
| Routing                   | React Router                                 | 7.x |
| Global state              | None (React Context if needed)               | — |
| i18n                      | react-i18next                                | latest at init |
| Accessibility audit       | axe-core + Lighthouse                        | latest at init |
| Tests                     | Vitest + Testing Library, Playwright         | latest at init |
| Lint / format             | ESLint + Prettier             | latest at init |
| Dependency scanning       | npm audit (CI) + Dependabot                  | — |
| Production server         | nginx (multi-stage Docker build)             | stable |

### 8.3 Remaining risks and unknowns

- **Builder depth not proven**: only 2 linked nodes were shown. The condition node with 2 branches, 4+ reactions and `{{ node.field }}` data mapping still have to be prototyped with React Flow.
- **Auth flows untested**: OAuth2 service subscription and the `/auth/callback` route were assessed from docs only; they depend on the back-end design.
- **OpenAPI client generation untested**: depends on the back-end publishing its OpenAPI file early.
- **Dependency management**: the React POC lost ~1h on version conflicts (it also mixes `react-router` 8 and `react-router-dom` 7). Starting from a clean Vite template, with pinned versions and a lockfile, should avoid it.
- **Accessibility**: no audit was run on either POC.
- **Learning curve**: nobody on the team has shipped a React app yet.
- **Not evaluated**: Svelte and Angular were not given a POC.

### 8.4 Decision

> **Approved by:** @Ariel Amriou on `2026-11-30`

**React + TypeScript, built with Vite, with a React Flow canvas for the workflow builder**, and the stack listed in §8.2.

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.5 Next steps

- [ ] Write / update the front-end technology selection document (Milestone 1)
- [ ] Initialise the web client with the selected stack (Vite React-TS template, config, lint, Dockerfile, CI)
- [ ] Prototype the builder: condition node with 2 branches, 4 reactions, data mapping between nodes
- [ ] Agree with the back-end on the OpenAPI file and the auth flow (server-driven, httpOnly cookie)
- [ ] Create the implementation tickets
- [ ] Delete or archive the POC code

---

## Reminders

- **2-hour POC, no more.**
- **No gold-plating**: the POC is throwaway, the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live.
