# Next.js — framework

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | Next.js 16 + TypeScript + npm + App Router (built-in routing) |
| Evaluated by        | @Pierrick Simon                                         |
| Date                | `2026-11-29`                                 |
| Time spent          | 2h                                           |

---

## Overview

Next.js is a React framework that adds file-based routing, server rendering and a build system on top of React. We considered it because it is well documented and very popular, and because routing is built in: to create a route, you create a directory inside `app/` with the name of the route and put a `page.tsx` file in it. No routing library is needed.

The stack evaluated is made of four parts:

| Part            | Choice                     | Why |
| --------------- | -------------------------- | --- |
| Framework       | Next.js 16 (React 19)      | React components, plus routing and build tooling included |
| Language        | TypeScript 5               | Default in `create-next-app`; types the props, the route params (`[id]`) and the client generated from the OpenAPI file (point 2) |
| Package manager | npm 10 (Node 22)           | Comes with Node, nothing extra to install; `package-lock.json` pins versions for CI and Docker. pnpm or Yarn also work with Next.js but were not tried |
| Route manager   | Next.js App Router         | Built in, file-based: no React Router or other routing library to add |

The catch for AREA: Next.js is a **full-stack** framework, which the specifications strongly discourage. This sheet checks how much that matters.

---

## Fit with the specifications

### 1. No business logic in the front-end

- **Specifications:** the web client only displays data and sends requests; all business logic lives on the server. "Full-stack" frameworks (front-end and back-end in the same project, like Next.js) are strongly discouraged.
- **Question:** can the technology be used as a pure client, without pushing us to write server code in the front-end?
- **Answer:** Next.js is the example the specifications give of a full-stack framework. By default, pages are Server Components that run on a Node server; in the POC, the build shows `/[id]` as rendered on the server and streamed to the browser. Next.js can be used as a pure client with `output: "export"` (static files only), but then server features are lost and dynamic routes such as `/[id]` must be handled on the client. Keeping it a pure client needs team discipline, because the framework makes writing server code in the front-end easy (Server Actions, API routes).
- **Result:** With effort

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI description of its API. It is the contract between the front-end and the back-end.
- **Question:** can API calls be generated or typed automatically from this description?
- **Answer (from the docs, not tested in the POC):** the same tools as for React work, because the code is TypeScript: `openapi-typescript` + `openapi-fetch`, or Orval, generate a typed client from the OpenAPI file.
- **Result:** OK (from docs)

### 3. Service list received from the server

- **Specifications:** the server provides the list of services, actions, reactions and their parameters. Nothing must be hard-coded in the front-end.
- **Question:** is it easy to display forms generated from JSON received from the server?
- **Answer (from the docs, not tested in the POC):** same as React: form libraries (React Hook Form, JSON Forms) can build forms from JSON fetched at runtime.
- **Result:** OK (from docs)

### 4. Workflow editor (the "builder")

- **Specifications:** on the web only, the user assembles a workflow: a trigger, optionally a condition with 2 branches, then reactions (at least 4 in the demo). They also pass data from one step to the next, for example `{{ trigger.subject }}`. The form is free (canvas, list of steps, wizard…) but must be justified.
- **Question:** can this editor be built with the technology, and with how much effort (existing library or hand-made)?
- **Answer:** the POC has buttons you can drag and drop anywhere on the window, written by hand with pointer events (no library), and the buttons keep their position when you change route. That shows interactive drag and drop works in Next.js. A real canvas would use React Flow, which works with Next.js as long as the component is marked `"use client"`. React Flow itself was not tested in this POC.
- **Result:** OK

### 5. Sign-in

- **Specifications:** three cases to handle on the front-end:
  - sign-up / sign-in with username and password, with account confirmation;
  - sign-in with an external account (e.g. "Sign in with Google", OIDC protocol);
  - granting the app permission to act on a third-party service (e.g. Gmail access, OAuth2 protocol).
- **Question:** how does the technology handle redirects to these providers and session storage?
- **Answer (from the docs, not tested in the POC):** Next.js has no built-in authentication. The common library, Auth.js (NextAuth), runs the OIDC / OAuth2 flows **inside the Next.js server**, which would move authentication logic into the front-end and go against point 1. For AREA, the flows should stay on our back-end: the front-end only redirects to the server, a route such as `app/auth/callback/page.tsx` receives the result, and the session is kept in an httpOnly cookie.
- **Result:** OK (from docs)

### 6. Accessibility

- **Specifications:** the site must meet WCAG level AA (contrast, keyboard navigation, screen readers…), and we must deliver an audit report (tool used, screens tested, what was fixed or not).
- **Question:** are components accessible by default, and are there tools to measure accessibility?
- **Answer (from the docs, not tested in the POC):** same as React: standard HTML and `aria-*` attributes, and accessible component libraries (React Aria, Radix). Next.js adds two things: the ESLint config includes `jsx-a11y` rules, and a route announcer reads the new page title to screen readers on navigation. axe-core and Lighthouse work for the audit. No audit was run.
- **Result:** OK (from docs)

### 7. Multiple languages

- **Specifications:** at least 2 languages, from sign-up to the creation of an AREA.
- **Question:** is there a simple, maintained translation solution?
- **Answer (from the docs, not tested in the POC):** `next-intl` is the usual choice for the App Router, and `react-i18next` also works. The Next.js docs explain i18n routing (`app/[lang]/...`) using the same dynamic route system as the POC's `[id]`. With a static export (point 1), language detection must be done on the client.
- **Result:** OK (from docs)

### 8. Browsers and screen sizes

- **Specifications:** the site works on common browsers and adapts to the screen size.
- **Question:** are there any browser compatibility or responsive limitations?
- **Answer (from the docs, not tested in the POC):** Next.js supports modern browsers (Chrome, Firefox, Edge, Safari) and Tailwind's responsive classes handle screen sizes. The drag and drop uses pointer events, so it works with both mouse and touch.
- **Result:** OK

### 9. Running with Docker

- **Specifications:** the whole product is built and run with Docker Compose, and the site must be reachable locally.
- **Question:** how do we build and serve the front-end in a container, and is it simple?
- **Answer (from the docs, not tested in the POC):** two options. By default the app needs a running Node server: `output: "standalone"` gives a small server folder, and the Next.js repo has an official multi-stage Dockerfile example. With `output: "export"`, the build gives static files that nginx can serve, like React. No Dockerfile was written in the POC; `npm run build` works locally.
- **Result:** OK (from docs)

### 10. Automated checks

- **Specifications:** on every contribution, lint, tests and build run automatically (CI).
- **Question:** are there good lint and test tools for this technology?
- **Answer (from the docs, not tested in the POC):** ESLint with `eslint-config-next` is set up by `create-next-app` (`npm run lint`). Tests: Vitest or Jest with Testing Library for components, and Playwright for end-to-end tests; the Next.js docs have a setup guide for each.
- **Result:** OK (from docs)

---

## Security

- **XSS protection by default / escaping:** same as React: displayed text is escaped automatically, so a script written by a user won't run. The only way around it is `dangerouslySetInnerHTML`, which we don't use.
- **Token and cookie handling, CSP compatibility:** the POC stores nothing in the browser. The plan is the same as React: our back-end keeps the session in an httpOnly cookie. A Content Security Policy can be set in `next.config.ts` headers or with a nonce in middleware.
- **Known vulnerabilities (CVE, `npm audit`), patch responsiveness:** `npm audit` finds 0 known vulnerabilities on the POC. However, running a Next.js server adds server-side risks: in 2025, Next.js had a critical middleware authorization bypass (CVE-2025-29927), and React Server Components had a critical remote code execution flaw (CVE-2025-55182). Both were patched quickly, but they only affect apps that run the Next.js server, which a pure-client setup would avoid.
- **Added attack surface (transitive dependencies, tree size):** about 290 packages installed, much less than the React POC with Create React App (about 1,500). The main extra surface is the Node server itself, if we use it.

---

## Scores


| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 3/5   | 0 audit flaws, but the Node server adds server-side risks |
| Client / server separation      | 2/5   | Full-stack by default, discouraged by the specifications |
| Accessibility                   | 4/5   | Same as React + route announcer, no audit yet |
| i18n                            | 4/5   | next-intl, extra work with a static export |
| Fit for the builder             | 4/5   | Drag and drop works, React Flow not tried |
| OpenAPI contract                | 5/5   | Same typed client generators as React |
| Team familiarity                | 2/5   | Only one of the four devs had used it |
| Docker build                    | 4/5   | Official Dockerfile, but needs a Node server or a static export |
| Maturity / community / docs     | 5/5   | Well documented, huge ecosystem |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Well documented | Full-stack framework, strongly discouraged by the specifications |
| Easy to code; a route is just a directory in `app/` with a `page.tsx` | Server Components by default: easy to put logic in the front-end by mistake |
| Routing built in, with dynamic routes (`[id]`) | Pure-client mode (`output: "export"`) loses some features |
| Project set up in one command, no dependency conflicts | Only one dev in the team had used it |
| Few dependencies (about 290 packages), 0 audit flaws | Server runtime adds attack surface (2025 critical CVEs) |

---

## POC


- **What was done:** project created with `create-next-app` (TypeScript, Tailwind, ESLint) without any issue; several routes (`/`, `/test`); a dynamic slug route `/[id]` that shows "Page n" and returns 404 if `id` is not a positive integer; Prev / Next buttons to move between `/1`, `/2`, …; and the buttons can be dragged and dropped anywhere on the window, keeping their position when the route changes.
- **Code:** `poc/` (next to this file)
- **Measurements:** JS 173 kB, CSS 2 kB (gzipped, all chunks), build in about 3s. No Docker image or accessibility audit.
- **Dead ends encountered:** a click at the end of a drag also triggered navigation; fixed by ignoring the click when the button moved more than 3 px.
