# [Spike][Front] Mobile client stack selection — Decision

> This spike settles **the whole mobile stack** (every layer) and ends with **a decision**, not production code. The POC is limited to **2 hours**.
> Each evaluated technology has its own directory `<technology>/` (e.g. `flutter/`), containing its sheet `SPIKE.md` made from [TEMPLATE.md](TEMPLATE.md), and its POC code in `poc/`.
> This document feeds the Milestone 1 deliverable: the mobile *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).

---

## 0. Metadata

| Field            | Value                                                        |
| ---------------- | ------------------------------------------------------------ |
| Owner            | @...                                                         |
| POC timebox      | **2h** per candidate                                         |
| Date             | `YYYY-MM-DD`                                                 |
| Status           | To do / In progress / Done (keep the right one)              |
| Issue / ticket   | #... (parent: #...)                                          |

---

## 1. Question

**Which technical stack should we use for the AREA mobile client, layer by layer?**

---

## 2. Context

### 2.1 Specifications requirements that constrain the mobile client

> Source: `docs/specifications/area-project.pdf`.

- [ ] **Presentation only**: business logic and rules live on the server; the client only displays and interacts.
- [ ] **OpenAPI contract**: the server serves an OpenAPI description of its API (with a browsable interface), which is the contract between clients and server, error responses included.
- [ ] **Full-stack frameworks strongly discouraged**: a single codebase blurs the client / server boundary and makes splitting work between members harder.
- [ ] **Android target**, with a **configurable application server address**. iOS is a bonus side quest.
- [ ] **WCAG level AA** + a committed **accessibility audit report** (what was measured, with which tool, on which screens, what was fixed or left unfixed and why).
- [ ] **At least 2 languages** on the whole main flow, from sign-up to the creation of an AREA.
- [ ] **Responsive, visually consistent, intuitive** (expected at Final).
- [ ] **Authentication**: local account (username / password) with account confirmation, sign-in through an external provider using **OIDC**, subscription to third-party services through their authorization mechanism (commonly **OAuth 2.0**).
- [ ] **Consume and monitor only**: the mobile client lists workflows, enables / disables them and shows what they did. **The builder is web only.**
- [ ] **Service discovery**: the catalogue (services, actions, reactions, parameters) is read from a server endpoint, **never hard-coded** in the client.
- [ ] **Docker Compose**: the whole product builds reproducibly and must **produce an installable Android application** (command and resulting artifact documented).
- [ ] **CI**: lint, tests and build on every contribution, with failures visible on the contribution.

### 2.2 Selected additional features that affect the mobile client

> To be completed once the group has selected its additional features.

- [ ] AI-REVIEW: list of pending reviews on mobile (acting on them is web only)
- [ ] SEC-AUTH: authentication hardening, also demonstrated on the mobile login
- [ ] SEC-DEPS: dependency scanning of both clients
- [ ] SEC-GDPR: user data export from the app
- [ ] SYS-OBS: execution / metrics views in the mobile client
- [ ] Other: ...

### 2.3 Team

- **Technologies already known:** ...
- **What we don't know:** ...

---

## 3. Out of scope

- Actual feature implementation
- Design / mock-ups
- Web client (separate spike: [../web/DECISION.md](../web/DECISION.md))
- Workflow builder (web only)
- ...

---

## 4. Layers and evaluation level

> - **POC**: 2-3 structuring layers, hard to change later or specific to these specifications. One sheet per candidate, with exploratory code.
> - **Docs**: secondary layers, compared from documentation.
> - **Default**: tooling, default choice without comparison, simply justified.
>
> **POC content (same for every candidate, as in the web spike):** several screens (routes) reachable through buttons, and buttons that can be **dragged and dropped** to move them on the screen.

| Layer                          | Candidates (suggested)                                                         | Level   | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | ------------------------------------------------------------------------------ | ------- | ------ | -------- | ---------------- | ------------------ |
| UI framework                   | Flutter, React Native (Expo), Kotlin + Jetpack Compose, Ionic / Capacitor      | POC     |        |          |                  |                    |
| Language                       | Dart, TypeScript, Kotlin                                                       | Default |        |          |                  |                    |
| API client (from OpenAPI)      | OpenAPI Generator (dart-dio / kotlin), openapi-typescript + openapi-fetch      | Docs    |        |          |                  |                    |
| Auth (OIDC + OAuth2 services)  | System browser + PKCE (flutter_appauth, expo-auth-session, AppAuth), server-driven flow | Docs |    |          |                  |                    |
| Secure storage (tokens)        | flutter_secure_storage, expo-secure-store, Android Keystore                    | Docs    |        |          |                  |                    |
| Local settings (server address)| shared_preferences, AsyncStorage, DataStore                                    | Docs    |        |          |                  |                    |
| UI kit                         | Material 3, React Native Paper, Compose Material 3                             | Docs    |        |          |                  |                    |
| Data fetching / state          | Riverpod, Bloc, Provider, TanStack Query, ViewModel                            | Docs    |        |          |                  |                    |
| Routing / navigation           | go_router, Expo Router / React Navigation, Navigation Compose                  | Docs    |        |          |                  |                    |
| i18n                           | flutter_localizations + intl (ARB), i18next, Android string resources          | Docs    |        |          |                  |                    |
| Accessibility audit            | Accessibility Scanner, TalkBack, Flutter semantics checks                      | Default |        |          |                  |                    |
| Tests                          | flutter_test + integration_test, Jest + RNTL, JUnit + Espresso                 | Default |        |          |                  |                    |
| Lint / format                  | flutter_lints + dart format, ESLint + Prettier, ktlint                         | Default |        |          |                  |                    |
| Dependency scanning            | Dependabot, OSV-Scanner, npm audit                                             | Default |        |          |                  |                    |
| APK build (Docker)             | Docker image with the Android SDK, Gradle image, EAS local build               | Default |        |          |                  |                    |

---

## 5. Comparison

### 5.1 Criteria weights

> Weights from 1 to 3, used in the sheets.

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        |        |
| Client / server separation      |        |
| Accessibility                   |        |
| i18n                            |        |
| OpenAPI contract                |        |
| Auth flows (OIDC / OAuth2)      |        |
| Team familiarity                |        |
| Android build (Docker / CI)     |        |
| Maturity / community / docs     |        |

### 5.2 Grid for structuring layers

> Score from the sheets (/5) × weight. Maximum: (sum of weights) × 5.

**Layer: UI framework**

| Criterion (weight)                 | Candidate A | Candidate B | Candidate C |
| ---------------------------------- | ----------- | ----------- | ----------- |
| Security ( )                       |             |             |             |
| Client / server separation ( )     |             |             |             |
| Accessibility ( )                  |             |             |             |
| i18n ( )                           |             |             |             |
| OpenAPI contract ( )               |             |             |             |
| Auth flows (OIDC / OAuth2) ( )     |             |             |             |
| Team familiarity ( )               |             |             |             |
| Android build (Docker / CI) ( )    |             |             |             |
| Maturity / community / docs ( )    |             |             |             |
| **Total**                          |             |             |             |

**Reading the grid:**

- ...

---

## 6. Acceptance criteria

- [ ] Every layer in §4 has a selected technology (or "none", justified)
- [ ] "POC" layers have one sheet per candidate and a grid (§5.2)
- [ ] Security is one of the criteria in every sheet
- [ ] At least one POC proves the risky points in practice (navigation between screens, drag and drop, installable APK)
- [ ] Remaining risks and unknowns are listed
- [ ] Follow-up tickets are created and linked
- [ ] Results shared with the team (daily / meeting / PR of this file)

---

## 7. Log

> Write as you go, **including dead ends** (material for the post-mortem).

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
|      |                |                   |

---

## 8. Results

### 8.1 Summary (3-5 lines)

...

### 8.2 Selected stack

| Layer | Technology | Version |
| ----- | ---------- | ------- |
|       |            |         |

### 8.3 Remaining risks and unknowns

- ...

### 8.4 Decision

> **Approved by:** @... on `YYYY-MM-DD`

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.5 Next steps

- [ ] Write / update the mobile technology selection document (Milestone 1)
- [ ] Initialise the mobile client with the selected stack (config, lint, CI, Dockerised APK build)
- [ ] Agree with the back-end on the OpenAPI file and the mobile auth flow
- [ ] Create the implementation tickets
- [ ] Delete or archive the POC code

---

## Reminders

- **2-hour POC, no more.**
- **No gold-plating**: the POC is throwaway, the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live.
