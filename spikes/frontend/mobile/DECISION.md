# [Spike][Front] Mobile client stack selection — Decision

> This spike settles **the whole mobile client stack** (every layer) and ends with **a decision**, not production code. The POC is limited to **2 hours**.
> Each evaluated technology has its own directory `<layer>-<technology>/` (e.g. `framework-react-native/`), containing its sheet `SPIKE.md` made from [TEMPLATE.md](TEMPLATE.md), and its POC code in `poc/`.
> This document feeds the Milestone 1 deliverable: the front-end *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).
> The web client stack is decided in [../web/DECISION.md](../web/DECISION.md) (**React + TypeScript + Vite**). Reusing knowledge, libraries and code from it is a criterion here, not an obligation.

---

## 0. Metadata

| Field            | Value                                               |
| ---------------- | --------------------------------------------------- |
| Owner            | @...                                                |
| POC timebox      | **2h** per candidate                                |
| Date             | `YYYY-MM-DD`                                        |
| Status           | To do / In progress / Done (keep the right one)     |
| Issue / ticket   | #...                                                |

---

## 1. Question

**Which technical stack should we use for the AREA mobile client, layer by layer?**

---

## 2. Context

### 2.1 Specifications requirements that constrain the mobile client

> Source: `docs/specifications/area-project.pdf`. Check the ones the choice must specifically address.

- [ ] **Presentation only**: business logic and rules live on the server; the client only displays and interacts.
- [ ] **OpenAPI contract**: the server serves an OpenAPI description of its API (with a browsable interface), which is the contract between clients and server, error responses included.
- [ ] **Android target**: the mobile client targets Android. **iOS is a bonus side quest**, not a requirement.
- [ ] **Configurable server address**: the user can set the network address of the application server from the app.
- [ ] **No builder on mobile**: the builder is web only. The mobile client **lists** workflows, **enables / disables** them and **shows what they did**. Building workflows from mobile is out of scope.
- [ ] **WCAG level AA** + a committed **accessibility audit report** (what was measured, with which tool, on which screens, what was fixed or left unfixed and why). Applies to **both** clients.
- [ ] **At least 2 languages** on the whole main flow, from sign-up to the creation of an AREA.
- [ ] **Authentication**: local account (username / password) with account confirmation, sign-in through an external provider using **OIDC**, subscription to third-party services through their authorization mechanism (commonly **OAuth 2.0**). On mobile this means a system browser + redirect back into the app.
- [ ] **Service discovery**: the catalogue (services, actions, reactions, parameters) is read from a server endpoint, **never hard-coded** in the client.
- [ ] **Feature parity counts**: the services / actions / reactions count is computed on **the less complete client**, so the mobile client must not lag behind the web one on what it exposes.
- [ ] **Docker Compose**: the whole product builds reproducibly, and the stack **must produce an installable Android application**. The documentation states the command and where the APK ends up.
- [ ] **CI**: lint, tests and build on every contribution, with failures visible on the contribution.

### 2.2 Selected additional features that affect the mobile client

> Source: `docs/specifications/area-additional_features.pdf`. Keep only the ones selected by the group.

- [ ] AI-REVIEW: the mobile client **lists pending reviews** (acting on them is web only)
- [ ] SEC-AUTH: the same login protections (callback replay, authorization code interception…) **demonstrated on the mobile login**, not only in the browser
- [ ] SEC-DEPS: dependency scanning of both clients (npm and / or Gradle)
- [ ] SYS-OBS: execution / metrics views in the mobile client
- [ ] Other: ...

### 2.3 Team

- **Technologies already known:** ...
- **What we don't know:** ...

---

## 3. Out of scope

- Actual feature implementation
- Design / mock-ups
- Web client (see [../web/DECISION.md](../web/DECISION.md))
- Workflow builder (web only, per the specifications)
- iOS build and App Store / Play Store publication (bonus, not required)
- Push notifications (not required by the specifications)
- ...

---

## 4. Layers and evaluation level

> We don't test everything in the 2-hour POC:
> - **POC**: 2-3 structuring layers, hard to change later or specific to these specifications. One sheet per candidate, with exploratory code.
> - **Docs**: secondary layers, compared from documentation. One short sheet per candidate, or just the row below.
> - **Default**: tooling, default choice without comparison, simply justified.

| Layer                          | Candidates (suggested)                                                    | Level  | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | ------------------------------------------------------------------------- | ------ | ------ | -------- | ---------------- | ------------------ |
| Mobile framework               | React Native (Expo), React Native CLI, Flutter, Kotlin + Jetpack Compose, Ionic / Capacitor | POC | [React Native](framework-react-native/SPIKE.md) |  |  |  |
| Language                       | TypeScript, Dart, Kotlin (follows the framework)                          | Default |       |          |                  |                    |
| APK build (in Docker)          | `expo prebuild` + Gradle, `eas build --local`, plain Gradle, Flutter CLI — no cloud build service | POC |  |  |  |  |
| Auth (OIDC + OAuth2 services)  | System browser (Custom Tabs) + deep link + PKCE: expo-auth-session / expo-web-browser, react-native-app-auth, AppAuth-Android, flutter_appauth | POC |  |  |  |  |
| Session / secure storage       | expo-secure-store, react-native-keychain, EncryptedSharedPreferences, flutter_secure_storage | Docs |  |  |  |  |
| Server address setting         | Settings screen + AsyncStorage / MMKV / DataStore; cleartext policy for LAN demos | Docs |  |  |  |  |
| API client (from OpenAPI)      | openapi-typescript + openapi-fetch (same as web), Orval, OpenAPI Generator (Kotlin / Dart) | Docs |  |  |  |  |
| Navigation                     | Expo Router, React Navigation, Jetpack Navigation, go_router              | Docs   |        |          |                  |                    |
| UI kit / styling               | React Native Paper, NativeWind, Tamagui, gluestack, Material 3 (Compose / Flutter) | Docs |  |  |  |  |
| Dynamic forms                  | React Hook Form + Zod (same as web), hand-made from the catalogue JSON    | Docs   |        |          |                  |                    |
| Data fetching / cache          | TanStack Query (same as web), hand-made `fetch`                           | Docs   |        |          |                  |                    |
| Global state                   | Context, Zustand, none                                                    | Docs   |        |          |                  |                    |
| i18n                           | i18next + react-i18next + expo-localization (same as web), Android string resources, flutter_localizations | Docs |  |  |  |  |
| Accessibility audit            | Android Accessibility Scanner, TalkBack manual pass, eslint-plugin-react-native-a11y, Espresso accessibility checks | Default |  |  |  |  |
| Tests                          | Jest + React Native Testing Library, Maestro, Detox                       | Default |       |          |                  |                    |
| Lint / format                  | ESLint + Prettier (same as web), ktlint, dart format                      | Default |       |          |                  |                    |
| Dependency scanning            | npm audit, Dependabot, OSV-Scanner, Gradle dependency check               | Default |       |          |                  |                    |
| APK distribution               | Shared Docker volume, APK served by the web container for download, CI artifact | Default |  |  |  |  |

---

## 5. Comparison

### 5.1 Criteria weights

> The specifications require relevant criteria **including security**. Weights from 1 to 3, used in the sheets.
> Compared to the web: "Fit for the builder" is replaced by "Fit for monitoring screens" (no builder on mobile), and three mobile-specific criteria are added: **mobile auth**, **reuse with the web stack** and **APK build in Docker** (replaces "Docker build").

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        |        |
| Client / server separation      |        |
| Accessibility                   |        |
| i18n                            |        |
| Fit for monitoring screens      |        |
| OpenAPI contract                |        |
| Mobile auth (OIDC / OAuth2)     |        |
| Reuse with the web stack        |        |
| Team familiarity                |        |
| APK build in Docker             |        |
| Maturity / community / docs     |        |

### 5.2 Grid for structuring layers

> One grid per "POC" layer. Copy the scores from the sheets × weights.

**Layer: Mobile framework**

| Criterion (weight)                 | Candidate A | Candidate B | Candidate C |
| ---------------------------------- | ----------- | ----------- | ----------- |
| Security ( )                       |             |             |             |
| Client / server separation ( )     |             |             |             |
| Accessibility ( )                  |             |             |             |
| i18n ( )                           |             |             |             |
| Fit for monitoring screens ( )     |             |             |             |
| OpenAPI contract ( )               |             |             |             |
| Mobile auth (OIDC / OAuth2) ( )    |             |             |             |
| Reuse with the web stack ( )       |             |             |             |
| Team familiarity ( )               |             |             |             |
| APK build in Docker ( )            |             |             |             |
| Maturity / community / docs ( )    |             |             |             |
| **Total**                          |             |             |             |

**Reading the grid:**

- ...

---

## 6. Acceptance criteria

- [ ] Every layer in §4 has a selected technology (or "none", justified)
- [ ] "POC" layers have one sheet per candidate and a grid (§5.2)
- [ ] Security is one of the criteria in every sheet
- [ ] At least one POC runs on an Android emulator or device
- [ ] At least one POC proves the risky points in practice: APK built in a container, server address changed at runtime, OAuth redirect back into the app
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

- [ ] Write / update the front-end technology selection document (Milestone 1)
- [ ] Initialise the mobile client with the selected stack (config, lint, CI)
- [ ] Add the APK build to Docker Compose and document the command and the artifact path
- [ ] Agree with the back-end on the OpenAPI file and the mobile auth flow (redirect URI, PKCE, token format)
- [ ] Create the implementation tickets
- [ ] Delete or archive the POC code

---

## Reminders

- **2-hour POC, no more.**
- **No gold-plating**: the POC is throwaway, the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live, on an Android device.
