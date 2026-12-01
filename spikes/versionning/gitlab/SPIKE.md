# GitLab — Versioning spike

> Sheet for **one** platform. Copy to `spikes/versioning/<platform>/SPIKE.md`. The comparison is made in [DECISION.md](DECISION.md).

| Field        | Value               |
| ------------ | ------------------- |
| Platform     | GitLab (gitlab.com, Free tier) |
| Evaluated by | Juliette Sistovaris |
| Date         | `2026-12-01`        |
| Time spent   | 30 min              |

---

## Overview

GitLab is a Git hosting platform with built-in CI/CD, issues, boards and a container registry. Its Community Edition can also be self-hosted. We are considering it as an alternative to GitHub for AREA.

---

## POC objectives

> Result: **OK** (done easily), **With effort** (done, with extra work) or **Blocking** (not done).

| # | Objective | How it was done | Result |
| - | --------- | --------------- | ------ |
| 1 | Protected repo (`main` only through reviewed PR / MR) | In the web UI: `main` is protected, direct pushes are blocked and only Maintainers can merge. On the Free tier, MR approvals are optional, so a review cannot be made mandatory. | OK |
| 2 | Ticket → merge flow (issue → branch → PR / MR → issue auto-closed) | In the web UI: the branch and MR were created from the issue, and `Closes #<id>` closed the issue on merge. | OK |

> Optional (secret detection, automatic dependency updates): not tested.

---

## Security

- **Branch protection:** blocks direct pushes and force-pushes to `main` and limits who can merge. Making approvals mandatory needs Premium.
- **CI secrets:** stored as masked and protected CI/CD variables, outside the repo.
- **Secret detection:** pipeline secret detection is available on the Free tier.
- **Dependency scanning:** GitLab's scanner needs Ultimate, so on the Free tier we would need an external tool (e.g. Renovate or OSV-Scanner in CI).
- **Access control:** role-based (Guest → Owner); 2FA can be enforced for the group.
---

## Scores (1 to 5)

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        | 3     | Secret detection is free, but required approvals and dependency scanning are paid. |
| CI / CD                         | 3     | GitLab CI is built in and complete; scored from the docs, not tested in the POC. |
| Code review & branch protection | 3     | Protected branches work, but reviews cannot be enforced on the Free tier. |
| Project tracking                | 2     | Issues, labels and a board are enough for basic tracking but less convenient to use. |
| Free-tier limits / cost         | 4     | The Free tier covers our needs, and self-hosting is possible. |
| Team familiarity                | 1     | Nobody in the team has used GitLab. |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| All-in-one: repo, CI, issues and registry in one place | Required MR approvals need Premium |
| Pipeline secret detection on the Free tier | Dependency scanning needs Ultimate |
| Can be self-hosted (Community Edition) | Nobody in the team knows it |
| Issue → branch → MR flow built into the UI | Project tracking less convenient |

---

## POC

- **Repo link:** `spikes/versioning/gitlab/`
