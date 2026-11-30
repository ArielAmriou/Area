# <Technology> — <Layer>

> Recap sheet for **one** technology evaluated during the mobile front-end spike.
> Copy this file to `spikes/frontend/mobile/<layer>-<technology>/SPIKE.md` (e.g. `framework-react-native/SPIKE.md`), one directory per candidate.
> The POC code goes in a `poc/` directory next to it.
> The comparison and final choice are made in [DECISION.md](DECISION.md).

---

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | (e.g. mobile framework, navigation, secure storage…) |
| Evaluated by        | @...                                         |
| Date                | `YYYY-MM-DD`                                 |
| Time spent          | 2h                                           |
| Tested on           | (emulator / physical device, Android version) |

---

## Overview

> What it is, and why we are considering it for the AREA mobile client.

...

---

## Fit with the specifications

> For each point: what the specifications require, the question to ask about the technology, and your answer.
> Remove the points that do not apply to this technology (e.g. the APK build for an i18n library).
> Result: keep only one word among **OK** (the technology helps meet the need), **With effort** (doable, but requires extra work) or **Blocking** (the technology prevents meeting the need).

### 1. No business logic in the client

- **Specifications:** the mobile client only displays data and sends requests to the application server; all business logic lives on the server.
- **Question:** can the technology be used as a pure client of an HTTP API, without pushing us to embed logic or a backend-as-a-service in the app?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI description of its API. It is the contract between the clients and the back-end.
- **Question:** can API calls be generated or typed automatically from this description? Can the code be shared with the web client?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 3. Configurable server address

- **Specifications:** the mobile client lets the user configure the network address of the application server.
- **Question:** can the API base URL be changed **at runtime** (settings screen, stored on the device) rather than baked in at build time? Does the platform allow plain HTTP to a LAN address during the demo (Android blocks cleartext traffic by default)?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 4. Service list received from the server

- **Specifications:** the server provides the list of services, actions, reactions and their parameters. Nothing must be hard-coded in the client.
- **Question:** is it easy to display screens and forms generated from JSON received from the server?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 5. Workflow monitoring

- **Specifications:** the builder is **web only**. The mobile client consumes and monitors workflows: it lists them, enables and disables them, and shows what they did (execution history).
- **Question:** are long lists, pull-to-refresh, toggles and detail screens straightforward and smooth?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 6. Sign-in

- **Specifications:** three cases to handle on the mobile client:
  - sign-up / sign-in with username and password, with account confirmation;
  - sign-in with an external account (e.g. "Sign in with Google", OIDC protocol);
  - granting the app permission to act on a third-party service (e.g. Gmail access, OAuth2 protocol).
- **Question:** how does the technology open the provider page (system browser / Custom Tabs, **not** an embedded WebView), come back to the app (deep link / app link redirect), use PKCE, and store the session securely (Android Keystore)?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 7. Accessibility

- **Specifications:** the app must meet WCAG level AA, and we must deliver an audit report (tool used, screens tested, what was fixed or not).
- **Question:** are components exposed to TalkBack with labels and roles, do they respect system font scaling, touch target size and contrast, and are there tools to measure accessibility?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 8. Multiple languages

- **Specifications:** at least 2 languages, on the whole main flow from sign-up to the creation of an AREA.
- **Question:** is there a simple, maintained translation solution, able to follow the device language?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 9. Android target and screen sizes

- **Specifications:** the mobile client targets Android. iOS is allowed but is a bonus side quest.
- **Question:** which minimum Android version is supported, does the app adapt to phone sizes and orientations, and how much work would iOS add?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 10. Installable APK with Docker

- **Specifications:** the whole product is built with Docker Compose, and the stack must **produce an installable Android application**. The documentation states the command and where the artifact ends up.
- **Question:** can the APK be built inside a container, without a cloud build service or an account (Android SDK image, build time, image size, signing)?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 11. Automated checks

- **Specifications:** on every contribution, lint, tests and build run automatically (CI).
- **Question:** are there good lint and test tools, and can the APK build run in CI in a reasonable time?
- **Answer:** ...  **Result:** OK / With effort / Blocking

---

## Security

> Mandatory (criterion explicitly required by the specifications).

- Token storage (Keystore / encrypted storage vs plain storage):
- OAuth on mobile: system browser vs WebView, PKCE, redirect / deep link hijacking:
- Network: HTTPS, cleartext traffic configuration, certificate handling:
- Secrets in the APK (none should be there: the APK can be decompiled), obfuscation:
- Android permissions requested:
- Known vulnerabilities (CVE, `npm audit` / Gradle dependency check), patch responsiveness:
- Added attack surface (transitive dependencies, native modules, tree size):

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](DECISION.md).

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        |       |         |
| Client / server separation      |       |         |
| Accessibility                   |       |         |
| i18n                            |       |         |
| Fit for monitoring screens      |       |         |
| OpenAPI contract                |       |         |
| Mobile auth (OIDC / OAuth2)     |       |         |
| Reuse with the web stack        |       |         |
| Team familiarity                |       |         |
| APK build in Docker             |       |         |
| Maturity / community / docs     |       |         |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
|           |            |

---

## POC

> Only if evaluated through a POC.

- **What was done:**
- **Code:** `poc/` (next to this file)
- **Run it:** (command, emulator / device used)
- **Measurements:** (APK size, build time, Docker image size, cold start time, Accessibility Scanner results…)
- **Dead ends encountered:**
