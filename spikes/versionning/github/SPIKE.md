# GitHub — Versioning spike

> Sheet for **one** platform. Copy to `spikes/versioning/<platform>/SPIKE.md`. The comparison is made in [DECISION.md](DECISION.md).

| Field        | Value               |
| ------------ | ------------------- |
| Platform     | GitHub (github.com) |
| Evaluated by | Juliette Sistovaris |
| Date         | `2026-12-01`        |
| Time spent   | 30 min              |

---

## Overview

GitHub is the most widely used Git hosting platform, with GitHub Actions for CI/CD, issues, Projects boards, a container registry (GHCR) and Dependabot. The whole team already uses it.

---

## POC objectives

> Result: **OK** (done easily), **With effort** (done, with extra work) or **Blocking** (not done).

| # | Objective | How it was done | Result |
| - | --------- | --------------- | ------ |
| 1 | Protected repo (`main` only through reviewed PR) | In the web UI: a branch protection rule (or ruleset) on `main` requires a PR with 1 approving review and blocks force-pushes. On the Free plan, this is only enforced on public repos. | OK |
| 2 | Ticket → merge flow (issue → branch → PR → issue auto-closed) | In the web UI: the branch was created from the issue ("Create a branch"), and `Closes #<id>` in the PR closed the issue on merge. | OK |

> Optional (secret detection, automatic dependency updates): not tested.

---

## Security

- **Branch protection:** required reviews, required status checks and no force-push. On the Free plan this only works on public repos; private repos need Pro (personal) or Team (organization).
- **CI secrets:** stored as encrypted Actions secrets and masked in logs; they are not passed to workflows triggered from forks.
- **Secret scanning / push protection:** free on public repos; private repos need the paid Secret Protection add-on.
- **Dependency scanning:** Dependabot alerts and automatic update PRs are available on all plans.
- **Access control:** repository roles (Read → Admin); 2FA can be enforced for the organization.

---

## Scores (1 to 5)

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 3     | Dependabot is free, but secret scanning and branch protection on private repos are paid. |
| CI / CD                         | 4     | GitHub Actions is built in, with many ready-made actions; scored from the docs, not tested in the POC. |
| Code review & branch protection | 4     | Required reviews and checks are complete, but only free on public repos. |
| Project tracking                | 4     | Issues, Projects boards and the issue → branch → PR flow are easy to use. |
| Free-tier limits / cost         | 3     | The main features are free on public repos; private repos lose branch protection and secret scanning. |
| Team familiarity                | 5     | The whole team already uses GitHub. |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| The whole team already knows it | Branch protection on private repos needs a paid plan |
| Dependabot alerts and update PRs on all plans | Secret scanning on private repos is paid |
| Large GitHub Actions ecosystem | No self-hosting on the free plan |
| Convenient Projects boards and PR reviews | |

---

## POC

- **Repo link:** `spikes/versioning/github/`
- **Dead ends encountered:** none if the repo is public. On a private repo with the Free plan, branch protection rules are not enforced.
