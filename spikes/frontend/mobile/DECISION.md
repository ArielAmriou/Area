# [Spike][Front] Mobile client stack selection — Decision

> This spike settles **the whole mobile stack** (every layer) and ends with **a decision**, not production code. The POC is limited to **2 hours**.
> Each evaluated technology has its own directory `<layer>-<technology>/` (e.g. `framework-flutter/`), containing its sheet `SPIKE.md` made from [TEMPLATE.md](TEMPLATE.md), and its POC code in `poc/`.
> This document feeds the Milestone 1 deliverable: the mobile *technology selection document* (several technologies evaluated against relevant criteria **including security**, documented comparison, concise and justified final choice, practical evidence such as exploratory code).

---

## 1. Question

**Which technical stack should we use for the AREA mobile client, layer by layer?**

---

## 2. Context

### 2.1 Specifications requirements that constrain the mobile client

> Source: `docs/specifications/area-project.pdf`.

- [x] **Presentation only**: business logic and rules live on the server; the client only displays and interacts.
- [x] **OpenAPI contract**: the server serves an OpenAPI description of its API (with a browsable interface), which is the contract between clients and server, error responses included.
- [x] **Full-stack frameworks strongly discouraged**: a single codebase blurs the client / server boundary and makes splitting work between members harder.
- [x] **Android target**, with a **configurable application server address**. iOS is a bonus side quest.
- [x] **WCAG level AA** + a committed **accessibility audit report** (what was measured, with which tool, on which screens, what was fixed or left unfixed and why).
- [x] **At least 2 languages** on the whole main flow, from sign-up to the creation of an AREA.
- [x] **Responsive, visually consistent, intuitive** (expected at Final).
- [x] **Authentication**: local account (username / password) with account confirmation, sign-in through an external provider using **OIDC**, subscription to third-party services through their authorization mechanism (commonly **OAuth 2.0**).
- [x] **Consume and monitor only**: the mobile client lists workflows, enables / disables them and shows what they did. **The builder is web only.**
- [x] **Service discovery**: the catalogue (services, actions, reactions, parameters) is read from a server endpoint, **never hard-coded** in the client.
- [x] **Docker Compose**: the whole product builds reproducibly and must **produce an installable Android application** (command and resulting artifact documented).
- [x] **CI**: lint, tests and build on every contribution, with failures visible on the contribution.

### 2.2 Selected additional features that affect the mobile client

- [ ] AI-REVIEW: list of pending reviews on mobile (acting on them is web only)
- [ ] SEC-AUTH: authentication hardening, also demonstrated on the mobile login
- [ ] SEC-DEPS: dependency scanning of both clients
- [ ] SEC-GDPR: user data export from the app
- [ ] SYS-OBS: execution / metrics views in the mobile client
- [ ] Other: ...

### 2.3 Team

- **Technologies already known:** JavaScript / TypeScript basics, and React from the web spike (React was selected for the web client, see [../web/DECISION.md](../web/DECISION.md)).
- **What we don't know:** React Native and Expo (read about, never really used), Flutter and Dart (unknown to the whole team), building and signing a release APK in Docker, mobile OIDC / OAuth2 flows (deep links, PKCE), TalkBack-based accessibility auditing.

---

## 3. Out of scope

- Actual feature implementation
- Design / mock-ups
- Web client (separate spike: [../web/DECISION.md](../web/DECISION.md))
- Workflow builder (web only)
- Kotlin + Jetpack Compose and Ionic / Capacitor: not given a POC within the timebox (see §4)
- Real auth flows, OpenAPI client generation and accessibility audits: assessed from documentation only

---

## 4. Layers and evaluation level

> - **POC**: 2-3 structuring layers, hard to change later or specific to these specifications. One sheet per candidate, with exploratory code.
> - **Docs**: secondary layers, compared from documentation.
> - **Default**: tooling, default choice without comparison, simply justified.
>
> **POC content (same for every candidate, as in the web spike):** several screens (routes) reachable through buttons, and buttons that can be **dragged and dropped** to move them on the screen.

| Layer                          | Candidates (suggested)                                                         | Level   | Sheets | Selected | Why (1 sentence) | Why not the others |
| ------------------------------ | ------------------------------------------------------------------------------ | ------- | ------ | -------- | ---------------- | ------------------ |
| UI framework                   | Flutter, React Native (Expo), Kotlin + Jetpack Compose, Ionic / Capacitor      | POC     | [React Native](framework-react-native/SPIKE.md), [Flutter](framework-flutter/SPIKE.md) | **React Native + Expo** | Highest weighted score (80 vs 78 / 105) and, above all, same language, libraries and OpenAPI types as the React web client (§5.2). | Flutter: Dart unknown to the team, nothing shared with the web, verbose OpenAPI client. Compose / Ionic: not tested. |
| Language                       | Dart, TypeScript, Kotlin                                                       | Default | All sheets | **TypeScript** | Same language as the web client; the types generated from the OpenAPI file can be shared. | Dart: new language for everyone. Kotlin: Android only. |
| API client (from OpenAPI)      | OpenAPI Generator (dart-dio / kotlin), openapi-typescript + openapi-fetch      | Docs    | All sheets | **openapi-typescript + openapi-fetch** | Same tool as the web, so the generated types can live in one shared place. | `dart-dio`: verbose and needs `build_runner`. |
| Auth (OIDC + OAuth2 services)  | System browser + PKCE (flutter_appauth, expo-auth-session, AppAuth), server-driven flow | Docs | All sheets | **System browser + PKCE (`expo-auth-session` / `expo-web-browser`), server-driven flow** | The login never runs in an in-app web view, PKCE protects the code, and the flow stays on the server like on the web. | In-app WebView: the app could read the password. |
| Secure storage (tokens)        | flutter_secure_storage, expo-secure-store, Android Keystore                    | Docs    | All sheets | **`expo-secure-store`** | Encrypted storage backed by the Android Keystore / iOS Keychain. | AsyncStorage: not encrypted, never for tokens. |
| Local settings (server address)| shared_preferences, AsyncStorage, DataStore                                    | Docs    | All sheets | **AsyncStorage** | Keeps the server address after a restart; nothing secret in it. | — |
| UI kit                         | Material 3, React Native Paper, Compose Material 3                             | Docs    | React Native sheet | **React Native Paper** | Material 3 look on Android, accessible components, already in the POC. | `react-native-login-screen` & co: little maintained, to remove. |
| Data fetching / state          | Riverpod, Bloc, Provider, TanStack Query, ViewModel                            | Docs    | — | **TanStack Query (+ React Context if needed)** | Same as the web: cache, loading / error states, pull to refresh. | Riverpod / Bloc: Flutter only. |
| Routing / navigation           | go_router, Expo Router / React Navigation, Navigation Compose                  | Docs    | All sheets | **Expo Router** | File-based routing on top of React Navigation, handles deep links for the auth callback. | Hand-made `useState` tabs (POC): no deep links, no back stack. |
| i18n                           | flutter_localizations + intl (ARB), i18next, Android string resources          | Docs    | All sheets | **i18next + react-i18next + `expo-localization`** | Same as the web, so translation files can be shared; follows the phone's language. | — |
| Accessibility audit            | Accessibility Scanner, TalkBack, Flutter semantics checks                      | Default | All sheets | **`eslint-plugin-react-native-a11y` + Accessibility Scanner + manual TalkBack pass** | Lint in CI, Scanner and TalkBack produce the evidence for the audit report. | Flutter semantics checks: Flutter only. |
| Tests                          | flutter_test + integration_test, Jest + RNTL, JUnit + Espresso                 | Default | React Native sheet | **Jest (`jest-expo`) + React Native Testing Library** | Standard for Expo, same Testing Library style as the web. Maestro later for end-to-end on a device. | — |
| Lint / format                  | flutter_lints + dart format, ESLint + Prettier, ktlint                         | Default | All sheets | **ESLint (`expo lint`) + Prettier + `tsc --noEmit`** | Works right away in the POC; the type check already found 1 error. | — |
| Dependency scanning            | Dependabot, OSV-Scanner, npm audit                                             | Default | All sheets | **`bun audit` / `npm audit` in CI + Dependabot** | Same as the web; `bun audit` already ran on the POC (1 medium flaw, build tooling only). | OSV-Scanner: only needed for Dart. |
| APK build (Docker)             | Docker image with the Android SDK, Gradle image, EAS local build               | Default | All sheets | **Docker image with JDK + Android SDK: `expo prebuild` then `./gradlew assembleRelease`** | Fully local and reproducible, no account needed. | EAS cloud build: needs an Expo account, does not fit the subject. |

---

## 5. Comparison

### 5.1 Criteria weights

> Weights from 1 to 3, used in the sheets.

| Criterion                       | Weight |
| ------------------------------- | ------ |
| Security                        | 2      |
| Client / server separation      | 3      |
| Accessibility                   | 3      |
| i18n                            | 1      |
| OpenAPI contract                | 3      |
| Auth flows (OIDC / OAuth2)      | 2      |
| Team familiarity                | 1      |
| Android build (Docker / CI)     | 3      |
| Maturity / community / docs     | 3      |

### 5.2 Grid for structuring layers

> Score from the sheets (/5) × weight. Maximum: 21 × 5 = **105**.

**Layer: UI framework**

| Criterion (weight)                 | React Native (Expo) | Flutter        |
| ---------------------------------- | ------------------- | -------------- |
| Security (2)                       | 4 × 2 = 8           | 4 × 2 = 8      |
| Client / server separation (3)     | 5 × 3 = 15          | 5 × 3 = 15     |
| Accessibility (3)                  | 3 × 3 = 9           | 4 × 3 = 12     |
| i18n (1)                           | 5 × 1 = 5           | 5 × 1 = 5      |
| OpenAPI contract (3)               | 5 × 3 = 15          | 3 × 3 = 9      |
| Auth flows (OIDC / OAuth2) (2)     | 4 × 2 = 8           | 4 × 2 = 8      |
| Team familiarity (1)               | 2 × 1 = 2           | 0 × 1 = 0      |
| Android build (Docker / CI) (3)    | 2 × 3 = 6           | 2 × 3 = 6      |
| Maturity / community / docs (3)    | 4 × 3 = 12          | 5 × 3 = 15     |
| **Total**                          | **80 / 105**        | **78 / 105**   |

**Reading the grid:**

- The two candidates are very close. React Native gains on the **OpenAPI contract (+6)** and **team familiarity (+2)**; Flutter gains on **accessibility (+3)** and **maturity (+3)**. Everything else is a tie.
- Removing team familiarity (the least objective criterion) gives a **tie at 78**. The grid alone does not decide: the decision comes from what the grid does not capture well, the **web client is React + TypeScript**. With React Native, the team learns one ecosystem for both clients and shares the OpenAPI types, the i18n files, TanStack Query and the form / validation logic with the web.
- The Flutter POC **proved more** than the React Native one: drag and drop, 4 widget tests and a release APK built locally (43 MB, ~37 s). The React Native POC ran only in Expo Go and has no drag and drop and no APK. This is the main weakness of the choice and is listed in §8.3. Drag and drop is not needed on mobile (no builder), but the **APK build in Docker is mandatory and must be proven first**.
- Both share the same risk on the Android build (2/5): the Docker image with the Android SDK is heavy (several GB) and a release keystore has to be set up, whatever the framework.

---

## 6. Acceptance criteria

- [x] Every layer in §4 has a selected technology (or "none", justified)
- [x] "POC" layers have one sheet per candidate and a grid (§5.2)
- [x] Security is one of the criteria in every sheet
- [ ] At least one POC proves the risky points in practice — partially: navigation between screens works in both POCs; drag and drop and a release APK were proven only by Flutter. The selected React Native stack has not built an APK yet (see §8.3)
- [x] Remaining risks and unknowns are listed
- [ ] Follow-up tickets are created and linked
- [ ] Results shared with the team (daily / meeting / PR of this file)

---

## 7. Log

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
| 2026-11-30 | Flutter project with the VS Code extension, Home screen + `/test` route | Works on the Android emulator (Pixel 7). |
| 2026-11-30 | Android emulator with the software renderer | **Dead end**: crash (SIGILL) on the first Flutter frame; fixed with `-gpu host` (`run-android.sh`). |
| 2026-11-30 | Numbered pages `/1`, `/2`… with `onGenerateRoute` and Prev / Next buttons | Works; Prev / Next replace the page so back returns to Home. |
| 2026-11-30 | Draggable buttons in Flutter | **Dead end** ×2: the button lagged ~18 px behind the finger (fixed with `DragStartBehavior.down`); a button dropped outside its row could not be tapped (fixed with `SizedBox.expand`). A drag never triggers a tap. |
| 2026-11-30 | Flutter checks and release build | `flutter analyze`: 0 issues; `flutter test`: 4 tests in ~1 s; release APK 43 MB universal / 15 MB arm64, built in ~37 s. `INTERNET` permission missing from the main manifest. |
| 2026-11-30 | Expo project (TypeScript, Bun) with `create-expo-app` | One command, no version problems. |
| 2026-11-30 | Bottom menu with 2 tabs: WebView of React Flow + login form (`react-native-login-screen`) | Works on an iPhone with Expo Go. Tabs switched with `useState` instead of Expo Router; login buttons only log to the console. Drag and drop not done. |
| 2026-11-30 | `bun audit`, `tsc --noEmit` on the React Native POC | 1 medium flaw (`minimatch`, build tooling only); ~350 packages, 602 MB `node_modules`; 1 type error in `index.tsx`. |
| 2026-12-01 | Weighted comparison (§5.2) | React Native 80, Flutter 78 / 105 (tie without familiarity) → React Native, for consistency with the React web client. |

---

## 8. Results

### 8.1 Summary (3-5 lines)

Two candidates got a 2-hour POC: React Native (Expo) and Flutter. Both are pure clients, both cover OIDC + PKCE, secure storage and i18n, and they end almost tied on the weighted grid (**80 vs 78 / 105**, a tie without team familiarity). Flutter's POC went further (drag and drop, tests, release APK), but **React Native wins because the web client is React + TypeScript**: one language and one ecosystem for the team, and the OpenAPI types, translations and data-fetching layer can be shared between both clients. The first task is to prove the **APK build in Docker**, which the React Native POC did not do.

### 8.2 Selected stack

> Versions are those observed in the POCs; layers not used in the POCs take the latest stable version at project init.

| Layer                       | Technology                                                   | Version |
| --------------------------- | ------------------------------------------------------------ | ------- |
| UI framework                | React Native + Expo                                          | RN 0.88.x, Expo SDK 58 |
| Language                    | TypeScript                                                   | 6.x |
| API client                  | openapi-typescript + openapi-fetch (shared with the web)     | latest at init |
| Auth                        | System browser + PKCE (`expo-auth-session`, `expo-web-browser`), server-driven flow | Expo SDK 58 |
| Secure storage (tokens)     | `expo-secure-store`                                          | Expo SDK 58 |
| Local settings              | AsyncStorage                                                 | latest at init |
| UI kit                      | React Native Paper (Material 3)                              | 5.x |
| Data fetching / state       | TanStack Query (+ React Context if needed)                   | latest at init |
| Routing / navigation        | Expo Router                                                  | Expo SDK 58 |
| i18n                        | i18next + react-i18next + `expo-localization`                | latest at init |
| Accessibility audit         | `eslint-plugin-react-native-a11y` + Accessibility Scanner + TalkBack | latest at init |
| Tests                       | Jest (`jest-expo`) + React Native Testing Library            | latest at init |
| Lint / format               | ESLint (`expo lint`) + Prettier + `tsc --noEmit`             | latest at init |
| Dependency scanning         | `bun audit` / `npm audit` in CI + Dependabot                 | — |
| APK build (Docker)          | JDK + Android SDK image, `expo prebuild` + `./gradlew assembleRelease` | — |

### 8.3 Remaining risks and unknowns

- **APK build in Docker not proven (biggest risk)**: the React Native POC only ran in Expo Go, which hides the real native build. An app that works in Expo Go can still fail at `prebuild` / Gradle. The Docker image (JDK + Android SDK) will be several GB and the build slow.
- **Release signing**: a release keystore must be created and kept out of the repository (same issue found with Flutter, which signed with the debug key).
- **Not tested on Android**: the React Native POC ran on an iPhone only.
- **Cleartext HTTP**: Android blocks plain HTTP by default; a local server address needs `usesCleartextTraffic` (or HTTPS), to document.
- **Auth flows untested**: deep link back to the app, PKCE and the server-driven flow were assessed from docs only; they depend on the back-end design. An App Link should be used instead of a custom scheme.
- **Accessibility**: no audit was run on either POC; React Native scored lower here (3/5) and needs manual labels.
- **Dependencies**: ~350 packages and 602 MB; the POC contains unused or little-maintained packages (`react-native-login-screen`, `react-native-text-input-interactive`, `pod-install`, `expo-glass-effect`, `react-native-webview`) to drop at init.
- **Expo churn**: Expo changes a lot between SDK versions; pin the SDK and upgrade on purpose.
- **Not evaluated**: Kotlin + Jetpack Compose and Ionic / Capacitor were not given a POC.

### 8.4 Decision

**React Native + Expo, in TypeScript, with React Native Paper and Expo Router**, and the stack listed in §8.2. Flutter remains the fallback if the APK build in Docker turns out to be blocking.

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.5 Next steps

- [ ] Write / update the mobile technology selection document (Milestone 1)
- [ ] Initialise the mobile client with the selected stack (clean Expo TypeScript template, config, lint, CI)
- [ ] **First**: prove the Dockerised release APK build (`expo prebuild` + Gradle) and install it on an Android device
- [ ] Agree with the back-end on the OpenAPI file and the mobile auth flow (deep link, PKCE, App Link)
- [ ] Share the generated OpenAPI types and the i18n files with the web client
- [ ] Create the implementation tickets
- [ ] Delete or archive the POC code

---

## Reminders

- **2-hour POC, no more.**
- **No gold-plating**: the POC is throwaway, the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live.
