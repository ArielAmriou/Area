# ADR-0006: Use React Native, Expo and TypeScript as the mobile client stack

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Ariel Amriou, Pierrick Simon
- **Scope:** frontend (mobile)

## Context and problem

The AREA mobile client only handles presentation: the business logic lives on the server ([ADR-0001](0001-use-python-fastapi-backend-stack.md)). It **lists workflows, enables or disables them and shows what they did**; the workflow builder is web only. The specifications require:

- an **Android** target with a **configurable server address** (iOS is a bonus);
- the server's **OpenAPI description** as the contract, and the service catalogue read from the server, never hard-coded;
- local, **OIDC** and **OAuth 2.0** sign-in flows;
- **WCAG level AA** with a committed audit report, and **at least 2 languages**;
- Docker Compose that **produces an installable Android application**, plus lint, tests and build in CI.

The web client is React + TypeScript ([ADR-0003](0003-use-react-vite-web-client-stack.md)). Nobody on the team has really used React Native, Expo, Flutter or Dart.

## Decision drivers

Weighted criteria from the spike (weight 1-3):

- Client / server separation, accessibility, OpenAPI contract, Android build (Docker / CI), maturity / community / docs (3)
- Security, auth flows (OIDC / OAuth2) (2)
- i18n, team familiarity (1)

## Considered options

Each candidate had a 2-hour POC: several screens reachable through buttons, and buttons that can be dragged and dropped.

### Option 1: React Native + Expo (80 / 105)

- **Pros:** same language, libraries and OpenAPI types as the React web client. Set up in one command. OIDC + PKCE, secure storage and i18n are covered by Expo modules.
- **Cons:** the POC ran only in Expo Go on an iPhone: no drag and drop, no Android test, no APK. Weaker accessibility (manual labels). ~350 packages, with several unused or little-maintained ones.

### Option 2: Flutter (78 / 105)

- **Pros:** the POC went further: drag and drop, 4 widget tests, and a release APK built locally (43 MB, ~37 s). Better accessibility and maturity scores.
- **Cons:** Dart is new to the whole team. Nothing is shared with the web client. The generated OpenAPI client is verbose and needs `build_runner`.

Kotlin + Jetpack Compose and Ionic / Capacitor were not given a POC.

## Decision

We choose **React Native with Expo, in TypeScript**. The grid is almost a tie (78 each without team familiarity), so the decision comes from what the grid does not capture well: **the web client is React + TypeScript**. The team learns one ecosystem for both clients, and the OpenAPI types, translations and data-fetching layer can be shared. **Flutter remains the fallback** if the APK build in Docker turns out to be blocking.

| Layer | Choice | Why |
| ----- | ------ | --- |
| UI framework | **React Native + Expo** (SDK pinned) | Highest score; same ecosystem as the web. |
| Language | **TypeScript** | Same as the web; OpenAPI types shared. |
| API client | **openapi-typescript + openapi-fetch** (shared with the web) | Same tool as the web, types in one shared place. |
| Auth | **System browser + PKCE** (`expo-auth-session`, `expo-web-browser`), server-driven flow | Login never runs in an in-app WebView, which could read the password. PKCE protects the code. |
| Secure storage | **`expo-secure-store`** | Backed by the Android Keystore / iOS Keychain. AsyncStorage is never used for tokens. |
| Local settings | **AsyncStorage** | Keeps the server address after a restart; nothing secret in it. |
| UI kit | **React Native Paper** (Material 3) | Material look on Android, accessible components. |
| Data fetching / state | **TanStack Query** (+ React Context if needed) | Same as the web: cache, loading / error states, pull to refresh. |
| Navigation | **Expo Router** | File-based routing that handles deep links for the auth callback. |
| i18n | **i18next + react-i18next + `expo-localization`** | Same as the web; translation files shared; follows the phone's language. |
| Accessibility audit | **`eslint-plugin-react-native-a11y`** + **Accessibility Scanner** + manual **TalkBack** pass | Lint in CI; Scanner and TalkBack provide the audit evidence. |
| Tests | **Jest (`jest-expo`) + React Native Testing Library** | Standard for Expo, same style as the web. |
| Lint / format | **ESLint (`expo lint`) + Prettier + `tsc --noEmit`** | The type check already found an error in the POC. |
| Dependency scanning | **`bun audit` / `npm audit`** in CI + **Dependabot** | Same as the web. |
| APK build (Docker) | **JDK + Android SDK image**: `expo prebuild` then `./gradlew assembleRelease` | Local and reproducible, no Expo account needed (EAS cloud build does not fit the subject). |

## Consequences

### Positive

- One language and one ecosystem for both clients: the OpenAPI types, i18n files, TanStack Query and the validation logic are shared with the web.
- Tokens stay in encrypted storage, and the login stays in the system browser.

### Negative

- **The APK build in Docker is not proven (the biggest risk).** An app that works in Expo Go can still fail at `prebuild` / Gradle. This must be the first task, and the image (JDK + Android SDK) will be several GB.
- The React Native POC was **never run on Android**.
- A release keystore must be created and kept out of the repository.
- Android blocks plain HTTP by default. A local server address needs `usesCleartextTraffic` or HTTPS, and this must be documented.
- Auth flows (deep link back to the app, PKCE, App Link) were only assessed from documentation.
- Accessibility scored lower than Flutter (3/5) and needs manual labels. No audit was run.
- Expo changes a lot between SDK versions: pin the SDK and upgrade on purpose. The unused POC packages must be dropped at init.

### Neutral

- If the Docker APK build is blocking, switching to Flutter needs a new ADR that supersedes this one.
- Kotlin + Jetpack Compose and Ionic / Capacitor were not evaluated.

## Links

- Evidence: [spikes/frontend/mobile/DECISION.md](../../spikes/frontend/mobile/DECISION.md), [React Native sheet](../../spikes/frontend/mobile/framework-react-native/SPIKE.md), [Flutter sheet](../../spikes/frontend/mobile/framework-flutter/SPIKE.md)
- Related: [ADR-0001](0001-use-python-fastapi-backend-stack.md), [ADR-0003](0003-use-react-vite-web-client-stack.md)
