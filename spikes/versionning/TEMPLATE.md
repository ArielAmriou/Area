# <Platform> — Versioning spike

> Sheet for **one** platform. Copy to `spikes/versioning/<platform>/SPIKE.md`. The comparison is made in [DECISION.md](DECISION.md).

| Field        | Value          |
| ------------ | -------------- |
| Platform     | GitHub / GitLab |
| Evaluated by | @...           |
| Date         | `YYYY-MM-DD`   |
| Time spent   | 2h             |

---

## POC objectives

> Result: **OK** (done easily), **With effort** (done, with extra work) or **Blocking** (not done).

| # | Objective                                                      | How it was done | Result |
| - | -------------------------------------------------------------- | --------------- | ------ |
| 1 | Protected repo (`main` only through reviewed PR / MR)          |                 |        |
| 2 | Ticket → merge flow (issue → branch → PR / MR → issue auto-closed) |              |        |

> Optional (secret detection, automatic dependency updates): ...

---

## Security

- Branch protection (required reviews, required checks, no force-push):
- CI secrets (storage, masking, access from forks):
- Secret scanning / push protection:
- Dependency scanning (alerts, automatic update PRs / MRs):
- Access control (roles, 2FA enforced):

---

## Scores (1 to 5)

| Criterion                       | Score | Comment |
| ------------------------------- | ----- | ------- |
| Security                        |       |         |
| CI / CD                         |       |         |
| Code review & branch protection |       |         |
| Project tracking                |       |         |
| Free-tier limits / cost         |       |         |
| Team familiarity                |       |         |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
|           |            |

---

## POC

- **Repo link:**
- **Dead ends encountered:**
