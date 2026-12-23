# Accessibility audit

The subject requires both clients to meet **WCAG 2.x level AA**. This report states what was measured, with which tool, on which screens, what was fixed and what was left unfixed.

> **Status: in progress.** Only the public screens of the web client (`/login`, `/register`) have been audited so far. The other screens, the mobile client and the manual checks are still to do (see [Still to audit](#still-to-audit)).

## Method

| | |
| - | - |
| Target | WCAG 2.x AA |
| Tool | Lighthouse 13.8.0, **Accessibility** category only (axe-core rules) |
| Ways it is run | 1. Lighthouse CI (`@lhci/cli` 0.17.0) on the production build, locally and in CI. 2. Chrome DevTools → Lighthouse on the running Docker stack. |
| Date | 2026-12-22 |
| Commit | `4c05d3f1` (branch `feat/accessibility/frontend/lighthouse`) |

### Automated check in CI

`frontend/web-area/lighthouserc.json` runs Lighthouse on `/login` and `/register`. The `lighthouse` job in `.github/workflows/test.yml` **fails if either page scores below 90**, so a regression is caught before merging.

Run it locally:

```bash
cd frontend/web-area
bun install
bun run build && bun run lighthouse   # HTML and JSON reports in lighthouse-report/
```

### Limits of Lighthouse

Lighthouse finds only part of the WCAG issues. A score of 100 means that none of its automated rules failed. **It does not prove AA conformance.** Lighthouse itself lists items to check by hand (keyboard focus, tab order, focus management…). Those manual checks are in [Still to audit](#still-to-audit).

## Results

### Web client

| Screen | Run | Form factor | Score | Passed rules | Failed rules |
| ------ | --- | ----------- | ----- | ------------ | ------------ |
| `/login` | Lighthouse CI, production build | Mobile (default) | **100** | 23 | 0 |
| `/register` | Lighthouse CI, production build | Mobile (default) | **100** | 24 | 0 |
| `/login` | Chrome DevTools, Docker stack (`https://localhost`) | Desktop | **100** | 20 | 0 |

The DevTools run was started on `https://localhost/`. When the user is logged out, the app redirects to `/login`, so the login screen is the page that was audited.

![Lighthouse in Chrome DevTools: Accessibility score 100 on the login screen](evidence/web-login-lighthouse.png)

*Lighthouse in Chrome DevTools on the login screen: Accessibility 100, 20 passed audits, 0 failed, 10 items to check by hand.*

### Keyboard (web client)

**Method:** each screen is used with the keyboard only, without a mouse: Tab / Shift+Tab to move, Enter and Space to activate, the arrow keys inside menus and lists, Esc to close dialogs and menus. Every WCAG AA rule below is checked on every screen.

- **Tested by:** …
- **Browser:** …
- **Date:** …
- **Commit:** …

| WCAG rule (AA) | What is checked |
| -------------- | --------------- |
| 2.1.1 Keyboard | Every action works without a mouse. |
| 2.1.2 No Keyboard Trap | Focus never gets stuck, and Esc closes dialogs and menus. |
| 2.4.3 Focus Order | The Tab order follows the visual order and makes sense. |
| 2.4.7 Focus Visible | The focused element is always visible. |
| 2.4.11 Focus Not Obscured | The focused element is never hidden by a header, a pop-up or a panel. |
| 3.2.1 On Focus | Focusing an element never triggers anything by itself, such as a navigation or a submit. |

**Results:** Yes = passed, No = failed (also listed under [Fixed](#fixed) or [Not fixed](#not-fixed)), - = not tested yet.

| Screen | 2.1.1 | 2.1.2 | 2.4.3 | 2.4.7 | 2.4.11 | 3.2.1 | Notes (Tab order, problems) |
| ------ | ----- | ----- | ----- | ----- | ------ | ----- | --------------------------- |
| `/login` | Yes | Yes | Yes | Yes | Yes | Yes | |
| `/register` | Yes | Yes | Yes | Yes | Yes | Yes | |
| `/` (home) | Yes | Yes | Yes | Yes | Yes | Yes | |
| `/automations/new` | Yes | Yes | Yes | Yes | Yes | Yes | Workflow builder: check that nodes can be selected, edited, connected and deleted with the keyboard. |
| `/automations/:id/edit` | Yes | Yes | Yes | Yes | Yes | Yes | |
| `/profile` | Yes | Yes | Yes | Yes | Yes | Yes | |

**Evidence:** short screen recordings of keyboard navigation, and a screenshot of the focus outline, saved in this folder:

- /docs/accessibility/evidence

### Zoom and reflow (web client)

**Method:** each screen is checked at **200% zoom** in a 1280 px wide window (Ctrl + `+`), and in a **320 px wide** viewport (DevTools device mode, zoom 100%).

| WCAG rule (AA) | What is checked |
| -------------- | --------------- |
| 1.4.4 Resize Text | At 200% zoom, all text and controls stay visible and usable, with nothing cut off or overlapping. |
| 1.4.10 Reflow | At 320 px wide, the content fits the width: no horizontal scrolling, nothing cut off. |

**Results:** Yes = passed, No = failed, - = not tested yet.

| Screen | 1.4.4 (200% zoom) | 1.4.10 (320 px wide) | Notes |
| ------ | ----------------- | -------------------- | ----- |
| `/login` | - | - | |
| `/register` | - | - | |
| `/` (home) | Yes | - | Tested at 500 px wide so far (no problem), still to test at 320 px. |
| `/services` | - | - | |
| `/automations/new` | - | - | |
| `/automations/:id/edit` | - | - | |
| `/profile` | - | - | |

**Evidence** (in [`evidence/`](evidence/)):

- `normal_sized_window.png`: home page at 100%, for comparison.
- `zoom_200%.png`: home page at 200% zoom.
- `300_by_500_px_window.png`: home page in a 500 × 300 px viewport.

### Screen reader (web client)

**Method:** the main flow is done with the **Orca** screen reader, using the keyboard only and without looking at the screen where possible.

- **Screen reader:** Orca 50.3, Ubuntu (GNOME, Wayland)
- **Browser:** Firefox 162.0 (snap)
- **Date:** …

**Setup note:** Firefox must be started **after** Orca. When Firefox was already open when Orca started, Orca only echoed the keys pressed ("tab") and read nothing from any page. After restarting Firefox with Orca running, Orca read the app normally. This is a setup issue of the test environment, not an accessibility problem in AREA.

| WCAG rule | What is checked |
| --------- | --------------- |
| 1.1.1 Non-text Content (A) | Icons and images have a text alternative: icon-only buttons say what they do. |
| 1.3.1 Info and Relationships (A) | Headings, lists and form labels are real elements, not just visual styles. |
| 2.4.6 Headings and Labels (AA) | Headings and labels describe their content clearly. |
| 3.3.1 Error Identification (A) | Form errors are described in text and read out. |
| 3.3.2 Labels or Instructions (A) | Every field has a label, and the required ones say so. |
| 4.1.2 Name, Role, Value (A) | Every control is read with its name, its role (button, link, switch…) and its state (on/off, expanded…). |
| 4.1.3 Status Messages (AA) | Messages such as "Saved" or an error are read out without moving the focus. |

**Results:** Yes = works, No = problem (also listed under [Fixed](#fixed) or [Not fixed](#not-fixed)), - = not tested yet.

| Step of the main flow | What Orca says | Works | Notes |
| --------------------- | -------------- | ----- | ----- |
| Register: fill in the form | | - | |
| Register: submit with an error (empty field, wrong email) | | - | |
| Log in | | - | |
| Log in: wrong password | | - | |
| Home: list of automations (name, on/off switch, edit, delete) | | - | |
| Services: connect a service | | - | |
| Create a workflow: add, connect and configure nodes | | - | |
| Save the workflow | | - | |
| Account menu: profile and log out | | - | |

### Mobile client

Not audited yet.

## Fixed

No issue was found on the audited screens, so nothing had to be fixed.

| Screen | Problem | WCAG criterion | Fix (PR) |
| ------ | ------- | -------------- | -------- |
| | | | |

## Not fixed

None so far.

| Screen | Problem | Impact on users | Why not fixed |
| ------ | ------- | --------------- | ------------- |
| | | | |

## Still to audit

- **Web, logged-in screens:** `/`, `/services`, `/automations/new`, `/automations/:id/edit`, `/profile`, with Lighthouse in DevTools (untick **Clear storage** to stay logged in), on desktop and mobile.
- **Web, manual checks:** fill in the [Keyboard](#keyboard-web-client), [Zoom and reflow](#zoom-and-reflow-web-client) and [Screen reader](#screen-reader-web-client) tables.
- **Mobile client:** every screen with TalkBack (Android) or VoiceOver (iOS), touch target size, text scaling, contrast.
