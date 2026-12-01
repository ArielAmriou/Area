# Flutter — UI framework

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | Flutter 3.50 + Dart 3.14 + Material 3 (`material_ui`) + Navigator (built-in routing) |
| Evaluated by        | @Pierrick Simon                              |
| Date                | `2026-11-30`                                 |
| Time spent          | 2h                                           |

---

## Overview

Flutter is Google's cross-platform UI toolkit. An app is written once in Dart and compiled to native code for Android (and iOS, web, desktop). Flutter does not use the platform's native widgets: it draws its own widgets with its own rendering engine, so the app looks the same on every device.

We considered it because the specifications target **Android first, with iOS as a bonus**: one Flutter codebase covers both. It is also a pure client framework, with nothing that pushes us to write server code in the app.

The stack evaluated is made of four parts:

| Part            | Choice                       | Why |
| --------------- | ---------------------------- | --- |
| Framework       | Flutter 3.50 (stable)        | One codebase for Android and iOS, own rendering, hot reload |
| Language        | Dart 3.14                    | The only language for Flutter; typed and null-safe, so the client generated from the OpenAPI file is typed (point 2) |
| Package manager | pub (`flutter pub`)          | Comes with Flutter; `pubspec.lock` pins versions for CI and Docker |
| Route manager   | Flutter `Navigator` (named routes + `onGenerateRoute`) | Built in, no extra package; `go_router` is the usual choice for larger apps but was not needed for the POC |

---

## Fit with the specifications

### 1. No business logic in the client

- **Specifications:** the mobile client only displays data and sends requests; all business logic lives on the server.
- **Question:** can the technology be used as a pure client, without pushing us to write server code in the app?
- **Answer:** yes. Flutter is a client-only framework: it has no server mode, no API routes, nothing that runs on our back-end. The app only calls the server over HTTP.
- **Result:** OK

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI description of its API. It is the contract between the clients and the back-end.
- **Question:** can API calls be generated or typed automatically from this description?
- **Answer (from the docs, not tested in the POC):** OpenAPI Generator has a `dart-dio` generator that produces typed Dart models and API classes from the OpenAPI file. The generated code is verbose, and it needs `build_runner` for serialization, which adds a code-generation step to the build and CI.
- **Result:** OK (from docs)

### 3. Service list received from the server

- **Specifications:** the server provides the list of services, actions, reactions and their parameters. Nothing must be hard-coded in the client.
- **Question:** is it easy to display screens generated from JSON received from the server?
- **Answer (from the docs, not tested in the POC):** yes. Flutter builds its screens in code, so building a list or a form from JSON fetched at runtime is a loop over the data that returns widgets. No special library is needed.
- **Result:** OK (from docs)

### 4. Monitoring workflows

- **Specifications:** the mobile client lists workflows, enables / disables them and shows what they did. Building workflows is web only.
- **Question:** how easy are lists, toggles and detail screens with this technology?
- **Answer (from the docs, not tested in the POC):** Material 3 includes everything needed: `ListView`, `Switch`, `RefreshIndicator` (pull to refresh) and detail pages through the same navigation as the POC.
- **Result:** OK (from docs)

### 5. Sign-in

- **Specifications:** three cases to handle in the app:
  - sign-up / sign-in with username and password, with account confirmation;
  - sign-in with an external account (e.g. "Sign in with Google", OIDC protocol);
  - granting the app permission to act on a third-party service (e.g. Gmail access, OAuth2 protocol).
- **Question:** how does the technology open the provider's page, come back to the app (deep link / redirect URI) and store the session securely?
- **Answer (from the docs, not tested in the POC):** `flutter_appauth` wraps AppAuth, the reference library for OAuth2 / OIDC on mobile. It opens the provider in the system browser (Custom Tabs on Android), uses PKCE, and comes back to the app through a redirect URI declared in the Android manifest. If the flow stays on our back-end instead, `flutter_web_auth_2` can open the server's sign-in page and catch the callback. Tokens go in `flutter_secure_storage` (Android Keystore).
- **Result:** OK (from docs)

### 6. Configurable server address

- **Specifications:** the user can configure the application server's network address.
- **Question:** can the address be changed at runtime and kept after a restart?
- **Answer (from the docs, not tested in the POC):** `shared_preferences` stores the address and the HTTP client reads it before each call. Warning: since Android 9, plain HTTP is blocked by default, so a local server address such as `http://192.168.x.x:8080` needs a network security config that allows cleartext traffic (ideally only for local addresses).
- **Result:** OK (from docs)

### 7. Accessibility

- **Specifications:** the app must meet WCAG level AA (contrast, touch target size, screen reader labels, font scaling…), and we must deliver an audit report (tool used, screens tested, what was fixed or not).
- **Question:** are widgets accessible by default (TalkBack), and are there tools to measure accessibility?
- **Answer (from the docs, not tested in the POC):** Flutter draws its own widgets, so it builds a separate *semantics tree* that Android's TalkBack reads. Material widgets fill it automatically: the POC's buttons are announced with their text. Custom widgets need a `Semantics` wrapper. For the audit: `flutter_test` has built-in guideline checks (`androidTapTargetGuideline`, `textContrastGuideline`, `labeledTapTargetGuideline`) that can run in CI, plus Google's Accessibility Scanner app on a device. No audit was run.
- **Result:** OK (from docs)

### 8. Multiple languages

- **Specifications:** at least 2 languages, from sign-up to the creation of an AREA.
- **Question:** is there a simple, maintained translation solution?
- **Answer (from the docs, not tested in the POC):** official solution: `flutter_localizations` + `intl`, with one `.arb` file per language and typed Dart code generated from it (`flutter gen-l10n`). A missing key is a compile error, not a blank text at runtime.
- **Result:** OK (from docs)

### 9. Android target and screen sizes

- **Specifications:** the app targets Android (iOS is a bonus) and adapts to the screen size.
- **Question:** are there any Android version or responsive limitations, and could the same code ship on iOS?
- **Answer:** the POC runs on the Android emulator (Pixel 7) and the project already contains the `ios/` folder, so the same code can ship on iOS (needs a Mac to build). Flutter's default minimum Android version is used (`flutter.minSdkVersion`). Screens adapt with `LayoutBuilder` / `MediaQuery`.
- **Result:** OK

### 10. Installable APK with Docker

- **Specifications:** the Docker Compose stack must produce an installable Android application.
- **Question:** how do we build the APK in a container, and is it simple?
- **Answer:** `flutter build apk --release` builds the APK in about 37 s on a warm machine (tested locally). In Docker, the community image `ghcr.io/cirruslabs/flutter` already contains Flutter and the Android SDK, so the build is one `RUN` line and the APK is copied to a volume. Not written in the POC. Two things are still to do: the release build is signed with the **debug key**, so a release keystore is needed, and the image is large (several GB, because of the Android SDK).
- **Result:** With effort

### 11. Automated checks

- **Specifications:** on every contribution, lint, tests and build run automatically (CI).
- **Question:** are there good lint and test tools for this technology?
- **Answer:** all built in and tried in the POC: `flutter analyze` with the official `flutter_lints` rules, `dart format`, and `flutter test` for widget tests. The POC has 4 widget tests (routes, Prev / Next, drag and drop, position kept across pages) that run in about 1 s without an emulator. `integration_test` covers end-to-end tests on a device.
- **Result:** OK

---

## Security

- **Token storage on the device:** the POC stores nothing. Plan: `flutter_secure_storage`, which uses the Android Keystore (encrypted), never `shared_preferences` for tokens.
- **Auth redirects:** `flutter_appauth` uses the system browser + PKCE, the recommended way for mobile apps (no web view, so the app never sees the provider password). The redirect should use an App Link (verified `https://` domain) rather than a custom scheme, which another app could also claim.
- **Network:** cleartext HTTP is blocked by default on Android 9+ (good), but it must be allowed for a local server (point 6). Found while building: the `INTERNET` permission is only in the debug and profile manifests, **not in the main one**, so a release APK could not call the server until it is added.
- **Known vulnerabilities, patch responsiveness:** Dart has no built-in audit command like `npm audit`. OSV-Scanner reads `pubspec.lock` and Dependabot supports pub, so scanning is possible in CI (not run in the POC). Flutter ships a stable release about every 3 months, with hotfixes in between.
- **Added attack surface:** 32 packages in `pubspec.lock` (direct + transitive), far fewer than npm-based stacks. The release APK only requests the permissions we declare. Plugins with native Android code (e.g. secure storage, AppAuth) add surface, and should be limited to well-maintained ones.

---

## Scores

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 4/5   | Keystore storage, AppAuth + PKCE, few packages; no built-in audit command |
| Client / server separation      | 5/5   | Pure client, no server mode at all |
| Accessibility                   | 4/5   | Semantics tree for TalkBack, guideline checks in tests; custom widgets need manual labels |
| i18n                            | 5/5   | Official, typed, generated from ARB files |
| OpenAPI contract                | 3/5   | `dart-dio` generator works, but verbose and needs `build_runner` |
| Auth flows (OIDC / OAuth2)      | 4/5   | `flutter_appauth` (AppAuth) covers OIDC + PKCE; not tried |
| Team familiarity                | 0/5      | Unknown framework and programming language. |
| Android build (Docker / CI)     | 2/5   | APK in about 37 s; Docker image heavy, release signing to set up |
| Maturity / community / docs     | 5/5   | Backed by Google, very good docs, large package ecosystem |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| One codebase for Android and the iOS bonus | Dart is a new language for all the team |
| Pure client, matches the specifications' client / server separation | Draws its own widgets: not native Android widgets, accessibility goes through the semantics tree |
| Everything built in: routing, lint, format, widget tests, i18n | Large APK (43 MB universal, 15 MB for arm64 only) |
| Widget tests run in about 1 s without an emulator | Docker build image is heavy (Android SDK) |
| Drag and drop needs no workaround: a drag never triggers the tap | No built-in dependency audit command |
| Few dependencies (32 packages) | Release signing and `INTERNET` permission must be set up by hand |

---

## POC

- **What was done:** project created with the VS Code Flutter extension. Built in three steps:
  1. a Home screen with a button that opens a `/test` route;
  2. numbered pages `/1`, `/2`, … (`onGenerateRoute`) opened by a **Pages** button from Home, with **Prev** / **Next** buttons (Prev disabled on page 1, Prev / Next replace the page so the back button returns to Home);
  3. every button can be dragged and dropped anywhere on the screen, and keeps its position when the page changes.
  Covered by 4 widget tests.
- **Code:** `poc/` (next to this file): `lib/main.dart` (routes), `lib/pages/`, `lib/widgets/draggable_button.dart`. Run on an emulator with `./run-android.sh`.
- **Measurements:** release APK 43.0 MB (universal) or 15.0 MB (`--split-per-abi`, arm64), built in about 37 s. `flutter test`: 4 tests in about 1 s. `flutter analyze`: no issues. No Docker image or accessibility audit.
- **Dead ends encountered:**
  - The Android emulator crashed (SIGILL) with the software renderer as soon as Flutter drew a frame; fixed by starting it with `-gpu host` (see `run-android.sh`).
  - The dragged button lagged about 18 px behind the finger, because Flutter waits for a small move before starting a drag; fixed with `dragStartBehavior: DragStartBehavior.down`.
  - A button dragged outside its row could no longer be tapped, because Flutter only checks taps inside the parent's area; fixed by making the row fill the whole page (`SizedBox.expand`).
  - Unlike the Next.js POC, a drag never triggered a click: Flutter's gesture system handles it by default.
