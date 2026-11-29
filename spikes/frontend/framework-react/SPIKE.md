# React — framework

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | React + reactflow + React Router + untitled ui|
| Evaluated by        | @Ariel Amriou                                |
| Date                | `2026-11-28`                                 |
| Time spent          | 2h                                           |

---

## Overview

Considering React is one of the most used javascript framework, and knowing that the component systems make creating clean ui very simple, react was an obvious option. Every member of the team had heard of it but we never had the oportunity to try it, so it was the time to learn the framework, it's good sides and limitations.

---

## Fit with the specifications

### 1. No business logic in the front-end

- **Specifications:** the web client only displays data and sends requests; all business logic lives on the server. "Full-stack" frameworks (front-end and back-end in the same project, like Next.js) are strongly discouraged.
- **Question:** can the technology be used as a pure client, without pushing us to write server code in the front-end?
- **Result:** OK

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI description of its API. It is the contract between the front-end and the back-end.
- **Question:** can API calls be generated or typed automatically from this description?
- **Result:** OK (from docs)

### 3. Service list received from the server

- **Specifications:** the server provides the list of services, actions, reactions and their parameters. Nothing must be hard-coded in the front-end.
- **Question:** is it easy to display forms generated from JSON received from the server?
- **Result:** OK (from docs)

### 4. Workflow editor (the "builder")

- **Specifications:** on the web only, the user assembles a workflow: a trigger, optionally a condition with 2 branches, then reactions (at least 4 in the demo). They also pass data from one step to the next, for example `{{ trigger.subject }}`. The form is free (canvas, list of steps, wizard…) but must be justified.
- **Question:** can this editor be built with the technology, and with how much effort (existing library or hand-made)?
- **Result:** OK

### 5. Sign-in

- **Specifications:** three cases to handle on the front-end:
  - sign-up / sign-in with username and password, with account confirmation;
  - sign-in with an external account (e.g. "Sign in with Google", OIDC protocol);
  - granting the app permission to act on a third-party service (e.g. Gmail access, OAuth2 protocol).
- **Question:** how does the technology handle redirects to these providers and session storage?
- **Answer (from the docs, not tested in the POC):** React has no built-in authentication. The POC only contains the sign-in / sign-up screens, without any real flow. According to the React Router docs, a dedicated route (e.g. `/auth/callback`) can receive the provider's redirect. The recommended approach is to let the server run the OIDC / OAuth2 flows and keep the session in an httpOnly cookie, so the front-end only redirects to the server and reads the result. If needed on the client side, libraries such as `oidc-client-ts` / `react-oidc-context` exist.
- **Result:** OK (from docs)

### 6. Accessibility

- **Specifications:** the site must meet WCAG level AA (contrast, keyboard navigation, screen readers…), and we must deliver an audit report (tool used, screens tested, what was fixed or not).
- **Question:** are components accessible by default, and are there tools to measure accessibility?
- **Answer (from the docs, not tested in the POC):** React renders standard HTML and supports every `aria-*` attribute; the React docs have an accessibility guide. The components used in the POC (Untitled UI) are built on React Aria, which handles keyboard navigation, focus and ARIA roles. To measure, axe-core (`@axe-core/react`) and Lighthouse work on any React app. Only observation from the POC: the build already reports `jsx-a11y` warnings (ESLint rules included by default), but no audit was run.
- **Result:** OK (from docs)

### 7. Multiple languages

- **Specifications:** at least 2 languages, from sign-up to the creation of an AREA.
- **Question:** is there a simple, maintained translation solution?
- **Answer (from the docs, not tested in the POC):** the main solutions are `react-i18next` (based on i18next) and FormatJS (`react-intl`). Both are widely used and actively maintained, and handle language switching, plurals and date / number formats.
- **Result:** OK (from docs)

### 8. Browsers and screen sizes

- **Specifications:** the site works on common browsers and adapts to the screen size.
- **Question:** are there any browser compatibility or responsive limitations?
- **Result:** OK

### 9. Running with Docker

- **Specifications:** the whole product is built and run with Docker Compose, and the site must be reachable locally.
- **Question:** how do we build and serve the front-end in a container, and is it simple?
- **Answer (from the docs, not tested in the POC):** `npm run build` produces static files in `build/` (checked locally: the build works), which can be served by nginx in a multi-stage Dockerfile (Node image to build, nginx image to serve). Since the app uses client-side routing (React Router), nginx must redirect unknown routes to `index.html`. No Dockerfile was written in the POC.
- **Result:** OK (from docs)

### 10. Automated checks

- **Specifications:** on every contribution, lint, tests and build run automatically (CI).
- **Question:** are there good lint and test tools for this technology?
- **Result:** OK (from docs)

---

## Security

- **XSS protection by default / escaping:** React automatically turns displayed text into plain text, so a malicious script written by a user won't run. The only way around it is a React function made for injecting raw HTML, which we don't use.
- **Token and cookie handling, CSP compatibility:** the POC stores nothing in the browser. The plan is to let the server keep the session in a cookie that JavaScript can't read. Restricting which scripts the page can run needs one extra setting with Create React App.
- **Known vulnerabilities (CVE, `npm audit`), patch responsiveness:** `npm audit` finds 32 known flaws, none critical. They are all in the tools used to build the project, not in the code users download. Create React App is no longer updated, so they won't be fixed; Vite would avoid most of them.
- **Added attack surface (transitive dependencies, tree size):** the project installs about 1,500 packages, mostly because of Create React App. The POC also uses two UI libraries at once (Untitled UI and MDB); only one should be kept.

---

## Scores


| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 4/5   | Safe by default; flaws only in build tools |
| Client / server separation      | 5/5   | Pure client, no server code |
| Accessibility                   | 4/5   | Accessible components, no audit yet |
| i18n                            | 5/5   | Mature libraries, not tested |
| Fit for the builder             | 4/5   | React Flow works, conditions not tried |
| OpenAPI contract                | 5/5   | Typed client generators exist |
| Team familiarity                | 2/5   | Never used but pretty well known |
| Docker build                    | 5/5   | Static build, served by nginx |
| Maturity / community / docs     | 5/5   | Most used, huge ecosystem |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| great documentations          | debuging package manager / depedencies issues can be quite long           |
| speed of developpement          | needs extra libs (routing, forms, i18n) |
| premade components          | Create React App deprecated |
| great worflow components lib (reactflow)          |            |
| good community          |            |

---

## POC


- **What was done:** React app with Tailwind and Untitled UI, a header navigation, a React Flow canvas with 2 linked nodes, and a sign-in / sign-up page (`/login`, UI only) with React Router.
- **Code:** `poc/` (next to this file)
- **Measurements:** JS 270 kB, CSS 19 kB (gzipped), build in 15s. No Docker image or accessibility audit.
- **Dead ends encountered:** version conflicts between dependencies took about 1 hour just to set up the project. Tailwind v4 not applied by Create React App, fixed with craco.
