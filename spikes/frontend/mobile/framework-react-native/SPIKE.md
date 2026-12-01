# React Native (Expo) — UI framework

## Identity

| Field               | Value                                        |
| ------------------- | -------------------------------------------- |
| Technology          | React Native + Expo SDK + React Native Paper + Expo Router |
| Evaluated by        | @Ariel Amriou                                |
| Date                | `2026-11-30`                                 |
| Time spent          | 2h                                           |

---

## Overview

React Native lets us make **an Android app and an iPhone app with the same code**. It is cross-platform, but it does not draw its own widgets: it uses the real native components of the phone. We write it in React and TypeScript, the same tools as our web client ([../../web/DECISION.md](../../web/DECISION.md)). So the team only has to learn one framework for both clients, and many web libraries also work on mobile.

Expo is a set of tools on top of React Native. It creates the project, handles the screens and navigation, and gives ready-made modules (login in the browser, secure storage, phone language…). With the **Expo Go** app, you scan a QR code and the app runs on your phone right away.

I had read a bit about React Native before, but I had never really used it.

---

## Fit with the specifications

> "(from docs)" means we did not try it in the POC: the answer comes from the documentation.

### 1. No business logic in the client

- **Specifications:** the mobile client only shows data and sends requests to the server. All the logic is on the server.
- **Question:** can the app stay a simple client that only talks to the server?
- **Answer:** Yes. The app just sends HTTP requests to the server. Expo has some server features, but they are only for websites, and we don't use them.  **Result:** OK

### 2. Server calls through the OpenAPI description

- **Specifications:** the server publishes an OpenAPI file that describes all its routes. It is the contract between the clients and the server.
- **Question:** can we generate the API calls and their types from this file?
- **Answer:** Yes. The tools chosen for the web (openapi-typescript + openapi-fetch) also work on React Native. We could even put the generated code in one place and use it in both clients.  **Result:** OK (from docs)

### 3. Service list received from the server

- **Specifications:** the server sends the list of services, actions and reactions with their parameters. Nothing is written in the app's code.
- **Question:** is it easy to build screens from the data sent by the server?
- **Answer:** Yes. We show a list (`FlatList`) and build the forms from the data, with the same form library as the web (React Hook Form + Zod). Paper gives the fields, switches and menus.  **Result:** OK (from docs)

### 4. Monitoring workflows

- **Specifications:** workflows are created on the web only. On mobile, the user sees the list of workflows, turns them on or off, and sees what they did.
- **Question:** is it easy to make lists, on/off switches and detail screens?
- **Answer:** Yes. The POC has a bottom menu with 2 tabs, and it works on the phone. Lists, "pull to refresh" and switches are basic React Native components. The home tab shows a web page (React Flow) inside the app: it works, but we won't need it because there is no builder on mobile.  **Result:** OK

### 5. Sign-in

- **Specifications:** sign up / sign in with a password, sign in with an external account (Google…), and give the app access to other services (Gmail…).
- **Question:** can the app open the login page of Google (or other), come back to the app after, and keep the session safely?
- **Answer:** Yes, with Expo modules (`expo-auth-session`, `expo-web-browser`). They open the phone's browser for the login, then a special link (deep link) brings the user back to the app. They also add PKCE, a protection so nobody can steal the login code. The session is saved in the phone's safe storage (`expo-secure-store`). In the POC, there is only a login form, and the buttons don't do anything yet.  **Result:** OK (from docs)

### 6. Configurable server address

- **Specifications:** the user must be able to change the server address from the app.
- **Question:** can we change the address while the app is running, and keep it after a restart?
- **Answer:** Yes: a settings screen where the user types the address, saved on the phone (AsyncStorage), so it is still there after a restart. Careful: by default, Android blocks plain HTTP (without HTTPS) in the final app. We will have to allow it in the config (`usesCleartextTraffic`), or use HTTPS on the server. Not done in the POC.  **Result:** With effort (from docs)

### 7. Accessibility

- **Specifications:** the app must follow the WCAG AA level (accessibility rules), and we must write a report about it.
- **Question:** does the app work with screen readers (TalkBack), and are there tools to check it?
- **Answer:** React Native works with the phone's screen readers (TalkBack on Android, VoiceOver on iPhone) if we add labels to the components. Text gets bigger when the user changes the size in the phone settings. Paper components already follow these rules. To check: a lint plugin (`eslint-plugin-react-native-a11y`), the Android "Accessibility Scanner" app, and a test by hand with TalkBack. Nothing checked in the POC yet.  **Result:** With effort (from docs)

### 8. Multiple languages

- **Specifications:** at least 2 languages, from sign-up to the creation of an AREA.
- **Question:** is there a simple translation tool?
- **Answer:** Yes, the same as the web (i18next), plus `expo-localization` to know the phone's language. We could share the translation files with the web.  **Result:** OK (from docs)

### 9. Android target and screen sizes

- **Specifications:** the app must work on Android (iPhone is a bonus) and adapt to the screen size.
- **Question:** are there limits on Android versions or screen sizes, and can the same code work on iPhone?
- **Answer:** The same code gives an Android app and an iPhone app. The POC ran on an **iPhone** with Expo Go. It did not run on Android yet, but nothing in the code is iPhone-only, and Expo Go also exists on Android. The POC only works in portrait mode (phone held upright). So the iPhone bonus costs almost nothing. To install a real iPhone app (not through Expo Go), we would need a Mac and an Apple developer account.  **Result:** OK

### 10. Installable APK with Docker

- **Specifications:** Docker must build an Android app file (an APK) that we can install on a phone.
- **Question:** how do we build the APK in Docker, and is it simple?
- **Answer:** Not tried yet: the POC only ran in Expo Go. From the docs, it takes 2 commands: `npx expo prebuild` (creates the Android project) then `./gradlew assembleRelease` (builds the APK). The Docker image needs Java and the Android tools, which are big (several GB), and the build takes a few minutes. Expo also has an online build service (EAS), which is easier, but it needs an account, so it doesn't fit the subject. **This is the biggest risk of this choice.**  **Result:** With effort (from docs)

### 11. Automated checks

- **Specifications:** on every push, the CI runs lint, tests and build.
- **Question:** are there good tools for lint and tests?
- **Answer:** Lint (`expo lint`) and type check (`tsc --noEmit`) work right away. Tests: Jest + React Native Testing Library for unit tests, Maestro for full scenarios on a phone. The type check already finds 1 error in the POC. The APK build will be the slowest step.  **Result:** OK

---

## Security

- **Token storage on the device:** in the phone's safe storage (`expo-secure-store`). Never in AsyncStorage, because it is not encrypted.
- **Auth redirects:** the login always opens in the phone's browser, never in a web page inside the app, otherwise the app could read the password. PKCE protects the login code. Another app could try to catch the link that brings the user back: "App Links" (Android) and "Universal Links" (iPhone) block that.
- **Network:** HTTPS by default. If we allow plain HTTP for the demo, we must write it in the docs.
- **Known vulnerabilities:** `bun audit` finds **1 medium flaw** in `minimatch`. It is only used to build the app, it is not inside the app.
- **Added attack surface:** about 350 packages (602 MB). Some small libraries (`react-native-login-screen`, `react-native-text-input-interactive`) are not maintained much. The POC shows a website inside the app (WebView): we don't need it, so we remove it. The app only asks for internet access. Anyone can open an APK and read the code, so no secret goes in the app.

---

## Scores

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 4/5   | Safe storage, login in the browser and PKCE are available. 1 medium flaw in the build tools. WebView and small libraries to remove. |
| Client / server separation      | 5/5   | The app only talks to the server. |
| Accessibility                   | 3/5   | Screen readers and big text work, Paper follows the rules, but nothing was checked. |
| i18n                            | 5/5   | Same tool as the web (i18next), follows the phone's language. |
| OpenAPI contract                | 5/5   | Same tools as the web, the generated code can be shared. |
| Auth flows (OIDC / OAuth2)      | 4/5   | Expo modules handle the browser, PKCE and the return to the app. Not tested. |
| Team familiarity                | 2/5   | We know React from the web spike. React Native: read about, never really used. |
| Android build (Docker / CI)     | 2/5   | No APK built. Possible, but the Android tools in Docker are heavy. |
| Maturity / community / docs     | 4/5   | Very used and well documented. But Expo changes a lot at every new version. |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Same language and libraries as the web: one thing to learn, shared code | APK build in Docker not tested, and the Android tools are heavy |
| Expo Go: the app runs on a real phone in a few minutes, no Android Studio or Xcode needed | Expo Go hides the real build: an app that works in Expo Go can still fail when building the APK |
| Ready-made Expo modules for login, safe storage and languages | Expo changes a lot at every new version (the `AGENTS.md` file warns about it) |
| Paper: accessible components with the Android look | Many dependencies (~350 packages, 602 MB) |
| Android and iPhone with the same code: the iPhone bonus is almost free | Small community libraries (login screen) are often not maintained |

---

## POC

> Common POC content: several screens reachable through buttons, and buttons you can drag and drop. Here, the screens are there (2 tabs), but **the drag and drop is not done**.

- **What was done:** an Expo project (TypeScript, Bun) with a bottom menu and 2 tabs. **Home** shows the React Flow website inside the app. **Settings** shows a login / sign-up form (`react-native-login-screen`). Its buttons only write in the console. Tested on an iPhone with Expo Go.
- **Code:** `poc/` (next to this file). Run it with `bun install`, then `bunx expo start`, then scan the QR code with the Expo Go app.
- **Measurements:**
  - Setup: one command (`create-expo-app`), no version problems.
  - `bun audit`: 1 medium flaw (minimatch, only in the build tools).
  - Dependencies: about 350 packages, `node_modules` is 602 MB.
  - Type check (`tsc --noEmit`) on `src/`: 1 error. In `index.tsx`, `route` has no type.
  - No APK was built, so we have no APK size, build time or Docker image size. No accessibility audit.
  - Other remarks: Expo Router is installed, but the tabs are changed by hand with a `useState`. Some packages and imports are not used (`react-native-text-input-interactive`, `pod-install`, `expo-glass-effect`…). The username and password are never sent to a server.
- **Dead ends encountered:** none worth noting.
