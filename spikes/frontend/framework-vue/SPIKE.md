# Vue — framework

## Identity

| Field               | Value                                                        |
| ------------------- | ------------------------------------------------------------ |
| Technology          | Vue + TypeScript + Vite + Bun + Bumblevue + Vue Flow + Vue Router |
| Evaluated by        | @Ariel Amriou                                                         |
| Date                | `2026-11-29`                                                 |
| Time spent          | 2h                                                           |

---

## Overview

...

---

## Fit with the specifications

### 1. No business logic in the front-end

- **Specifications:** the web client only displays data and sends requests; all business logic lives on the server. "Full-stack" frameworks (front-end and back-end in the same project, like Next.js) are strongly discouraged.
- **Question:** can the technology be used as a pure client, without pushing us to write server code in the front-end?
- **Answer:** the POC is a plain Vite app that builds to static files, with no server code.
- **Result:** OK

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI description of its API. It is the contract between the front-end and the back-end.
- **Question:** can API calls be generated or typed automatically from this description?
- **Answer (from the docs, not tested in the POC):** generators such as `openapi-typescript` or Orval produce TypeScript types and clients that work with any framework, Vue included.
- **Result:** OK (from docs)

### 3. Service list received from the server

- **Specifications:** the server provides the list of services, actions, reactions and their parameters. Nothing must be hard-coded in the front-end.
- **Question:** is it easy to display forms generated from JSON received from the server?
- **Answer (from the docs, not tested in the POC):** Vue can pick which component to display at runtime (`<component :is="...">`), which makes it possible to build a form field by field from the server's JSON.
- **Result:** OK (from docs)

### 4. Workflow editor (the "builder")

- **Specifications:** on the web only, the user assembles a workflow: a trigger, optionally a condition with 2 branches, then reactions (at least 4 in the demo). They also pass data from one step to the next, for example `{{ trigger.subject }}`. The form is free (canvas, list of steps, wizard…) but must be justified.
- **Question:** can this editor be built with the technology, and with how much effort (existing library or hand-made)?
- **Answer:** the POC displays a Vue Flow canvas (`@xyflow/vue`) with 2 linked nodes. Conditions and data passing were not tried.
- **Result:** OK

### 5. Sign-in

- **Specifications:** three cases to handle on the front-end:
  - sign-up / sign-in with username and password, with account confirmation;
  - sign-in with an external account (e.g. "Sign in with Google", OIDC protocol);
  - granting the app permission to act on a third-party service (e.g. Gmail access, OAuth2 protocol).
- **Question:** how does the technology handle redirects to these providers and session storage?
- **Answer (from the docs, not tested in the POC):** Vue has no built-in authentication. The POC has a `/login` route showing only a title, and an auth helper (`useAuthComp.js`, based on `@websanova/vue-auth`) that is not connected to anything. With Vue Router, a dedicated route (e.g. `/auth/callback`) can receive the provider's redirect. As for React, the simplest is to let the server run the OIDC / OAuth2 flows and keep the session in an httpOnly cookie.
- **Result:** OK (from docs)

### 6. Accessibility

- **Specifications:** the site must meet WCAG level AA (contrast, keyboard navigation, screen readers…), and we must deliver an audit report (tool used, screens tested, what was fixed or not).
- **Question:** are components accessible by default, and are there tools to measure accessibility?
- **Answer (from the docs, not tested in the POC):** Vue renders standard HTML, supports every `aria-*` attribute, and its docs have an accessibility guide. axe-core and Lighthouse work on any Vue app. The accessibility of Bumblevue components was not checked.
- **Result:** OK (from docs)

### 7. Multiple languages

- **Specifications:** at least 2 languages, from sign-up to the creation of an AREA.
- **Question:** is there a simple, maintained translation solution?
- **Answer (from the docs, not tested in the POC):** `vue-i18n` is the standard solution, maintained by the Vue ecosystem. It handles language switching, plurals and date / number formats.
- **Result:** OK (from docs)

### 8. Browsers and screen sizes

- **Specifications:** the site works on common browsers and adapts to the screen size.
- **Question:** are there any browser compatibility or responsive limitations?
- **Answer:** Vite handles browser compatibility of the build.
- **Result:** OK

### 9. Running with Docker

- **Specifications:** the whole product is built and run with Docker Compose, and the site must be reachable locally.
- **Question:** how do we build and serve the front-end in a container, and is it simple?
- **Answer (from the docs, not tested in the POC):** the build produces static files in `dist/`, which can be served by nginx in a multi-stage Dockerfile (Bun image to build, nginx image to serve). Since the app uses client-side routing (Vue Router), nginx must redirect unknown routes to `index.html`. No Dockerfile was written in the POC.
- **Result:** OK (from docs)

### 10. Automated checks

- **Specifications:** on every contribution, lint, tests and build run automatically (CI).
- **Question:** are there good lint and test tools for this technology?
- **Answer (from the docs, not tested in the POC):** ESLint has an official Vue plugin, and Vitest (made by the Vite team) with Vue Test Utils covers tests. `vue-tsc` already checks types during the build.
- **Result:** OK (from docs)

---

## Security

- **XSS protection by default / escaping:** Vue automatically turns displayed text into plain text, so a malicious script written by a user won't run. The only way around it is `v-html`, which injects raw HTML and is not used.
- **Token and cookie handling, CSP compatibility:** the POC stores nothing in the browser. The auth helper (`vue-auth`) is not connected; by default it keeps the token where JavaScript can read it, so we would rather let the server keep the session in a cookie. Vue templates are compiled at build time, so restricting which scripts the page can run needs no extra setting.
- **Known vulnerabilities (CVE, `npm audit`), patch responsiveness:** `npm audit` finds 0 known flaws.
- **Added attack surface (transitive dependencies, tree size):** about 200 packages, far fewer than the React POC (~1,500). Vuex and `vue-auth` are installed but unused, and could be removed.

---

## Scores

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 5/5   | Safe by default, 0 known flaws |
| Client / server separation      | 5/5   | Pure client, no server code |
| Accessibility                   | 3/5   | Vue is fine, UI kit not checked |
| i18n                            | 5/5   | Official library, not tested |
| Fit for the builder             | 4/5   | Vue Flow works, conditions not tried |
| OpenAPI contract                | 5/5   | Typed client generators exist |
| Team familiarity                |   0/5    | No familiarity at all        |
| Docker build                    | 5/5   | Static build, served by nginx |
| Maturity / community / docs     | 4/5   | Active community, smaller than React; docs not always clear |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Vite handles compatibility and saves time | Vue components not easy to use |
| Bun is very fast and simple to use | Docs not always clear |
| Few dependencies, 0 known flaws | Smaller community than some competitors |

---

## POC

- **What was done:** Vue + TypeScript app built with Vite and Bun, using Bumblevue (Aura theme). A Bumblevue menu bar, a Vue Flow canvas with 2 linked nodes, and a `/login` page (title only) with Vue Router.
- **Code:** `poc/` (next to this file)
- **Measurements:** JS 133 kB, CSS 7 kB (gzipped), Vite build in under 1s. `bun run build` currently fails at the type check (2 unused imports in `Home.vue`: `Controls`, `MiniMap`). No Docker image or accessibility audit.
- **Dead ends encountered:** a lot of issues wiring the Bumblevue navbar to Vue Router, because the docs are not the clearest.
