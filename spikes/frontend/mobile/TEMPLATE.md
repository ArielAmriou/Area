# <Technology> — <Layer>

> Recap sheet for **one** technology evaluated during the mobile spike.
> Copy this file to `spikes/frontend/mobile/<technology>/SPIKE.md` (e.g. `flutter/SPIKE.md`), one directory per candidate.
> The POC code goes in a `poc/` directory next to it.
> The comparison and final choice are made in [DECISION.md](DECISION.md).

---

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | (e.g. UI framework, API client, i18n…)       |
| Evaluated by        | @...                                         |
| Date                | `YYYY-MM-DD`                                 |
| Time spent          | 2h                                           |

---

## Overview

> What it is (native, cross-platform, web view…), and why we are considering it for AREA.

...

---

## Fit with the specifications

> For each point: what the specifications require, the question to ask about the technology, and your answer.
> Remove the points that do not apply to this technology (e.g. sign-in for an i18n library).
> Result: keep only one word among **OK** (the technology helps meet the need), **With effort** (doable, but requires extra work) or **Blocking** (the technology prevents meeting the need).

### 1. No business logic in the client

- **Specifications:** the mobile client only displays data and sends requests; all business logic lives on the server.
- **Question:** can the technology be used as a pure client, without pushing us to write server code in the app?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI description of its API. It is the contract between the clients and the back-end.
- **Question:** can API calls be generated or typed automatically from this description?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 3. Service list received from the server

- **Specifications:** the server provides the list of services, actions, reactions and their parameters. Nothing must be hard-coded in the client.
- **Question:** is it easy to display screens generated from JSON received from the server?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 4. Monitoring workflows

- **Specifications:** the mobile client lists workflows, enables / disables them and shows what they did. Building workflows is web only.
- **Question:** how easy are lists, toggles and detail screens with this technology?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 5. Sign-in

- **Specifications:** three cases to handle in the app:
  - sign-up / sign-in with username and password, with account confirmation;
  - sign-in with an external account (e.g. "Sign in with Google", OIDC protocol);
  - granting the app permission to act on a third-party service (e.g. Gmail access, OAuth2 protocol).
- **Question:** how does the technology open the provider's page, come back to the app (deep link / redirect URI) and store the session securely?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 6. Configurable server address

- **Specifications:** the user can configure the application server's network address.
- **Question:** can the address be changed at runtime and kept after a restart?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 7. Accessibility

- **Specifications:** the app must meet WCAG level AA (contrast, touch target size, screen reader labels, font scaling…), and we must deliver an audit report (tool used, screens tested, what was fixed or not).
- **Question:** are widgets accessible by default (TalkBack), and are there tools to measure accessibility?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 8. Multiple languages

- **Specifications:** at least 2 languages, from sign-up to the creation of an AREA.
- **Question:** is there a simple, maintained translation solution?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 9. Android target and screen sizes

- **Specifications:** the app targets Android (iOS is a bonus) and adapts to the screen size.
- **Question:** are there any Android version or responsive limitations, and could the same code ship on iOS?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 10. Installable APK with Docker

- **Specifications:** the Docker Compose stack must produce an installable Android application.
- **Question:** how do we build the APK in a container, and is it simple?
- **Answer:** ...  **Result:** OK / With effort / Blocking

### 11. Automated checks

- **Specifications:** on every contribution, lint, tests and build run automatically (CI).
- **Question:** are there good lint and test tools for this technology?
- **Answer:** ...  **Result:** OK / With effort / Blocking

---

## Security

> Mandatory (criterion explicitly required by the specifications).

- Token storage on the device (secure storage, not plain preferences):
- Auth redirects (PKCE, deep links, system browser vs web view):
- Network (HTTPS, cleartext traffic config):
- Known vulnerabilities (CVE, dependency audit), patch responsiveness:
- Added attack surface (plugins / native dependencies, permissions requested):

---

## Scores

> From 1 to 5. Weights are defined in [DECISION.md](DECISION.md).

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        |       |         |
| Client / server separation      |       |         |
| Accessibility                   |       |         |
| i18n                            |       |         |
| OpenAPI contract                |       |         |
| Auth flows (OIDC / OAuth2)      |       |         |
| Team familiarity                |       |         |
| Android build (Docker / CI)     |       |         |
| Maturity / community / docs     |       |         |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
|           |            |

---

## POC

> Only if evaluated through a POC. Same content for every candidate: several screens (routes) reachable through buttons, and buttons that can be dragged and dropped to move them on the screen.

- **What was done:**
- **Code:** `poc/` (next to this file)
- **Measurements:** (APK size, build time, Docker image size, accessibility score…)
- **Dead ends encountered:**
