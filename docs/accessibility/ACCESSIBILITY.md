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

![Lighthouse in Chrome DevTools: Accessibility score 100 on the login screen](web-login-lighthouse.png)

*Lighthouse in Chrome DevTools on the login screen: Accessibility 100, 20 passed audits, 0 failed, 10 items to check by hand.*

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
- **Web, manual checks:** keyboard only (tab order, visible focus, no keyboard trap), screen reader (e.g. Orca on Linux), 200% zoom, the React Flow workflow builder.
- **Mobile client:** every screen with TalkBack (Android) or VoiceOver (iOS), touch target size, text scaling, contrast.
