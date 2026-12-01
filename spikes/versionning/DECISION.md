# [Spike][Versioning] Versioning platform selection — Decision

> This spike picks **the versioning platform** (Git hosting + CI + project tracking) and ends with **a decision**. The POC is limited to **2 hours** per candidate.
> Each candidate has its own sheet, made from [TEMPLATE.md](TEMPLATE.md), in `spikes/versioning/<technology>/SPIKE.md`.

---

## 1. Question

**Which platform should host AREA's code, run its CI and track its work?**

**Answer: GitHub, with GitHub Actions for CI, Issues + Projects for tracking, and Dependabot for dependency updates.**

---

## 2. POC objectives

Each candidate implements the **same two things**:

| # | Objective              | What it must do                                                                                         |
| - | ---------------------- | ------------------------------------------------------------------------------------------------------- |
| 1 | **Protected repo**     | Create the repo; `main` accepts changes only through a reviewed PR / MR.                                |
| 2 | **Ticket → merge flow**| Open an issue, branch from it, open a linked PR / MR, merge it, and see the issue closed automatically. |

Optional, if time remains: a pushed fake secret is detected or blocked; a dependency update is proposed automatically.

---

## 3. Context

### 3.1 Requirements that constrain versioning

- [x] **CI / tests**: tests run without manual steps, on success and failure paths.
- [x] **Docker Compose**: images (server, web client, mobile build) are built reproducibly.
- [x] **Team workflow**: reviews, issue tracking and a branching strategy are documented.

### 3.2 Selected additional features that affect versioning

- [ ] SEC-DEPS: dependency scanning
- [ ] SYS-SECRETS: secrets management (CI secrets, no secrets in the repo)

### 3.3 Team

- **Already known:** GitHub (repos, PRs, issues), used by the whole team.
- **Unknown:** nobody has used GitLab.

---

## 4. Layers

> **POC**: the platform (§2). **Docs**: compared from documentation. **Default**: chosen without comparison, simply justified.

| Layer                 | Candidates                                     | Level   | Sheets                                                     | Selected | Why | Why not the others |
| --------------------- | ---------------------------------------------- | ------- | ---------------------------------------------------------- | -------- | --- | ------------------ |
| Platform              | GitHub, GitLab                                 | POC     | [GitHub](github/SPIKE.md), [GitLab](gitlab/SPIKE.md)       | **GitHub** | Highest score (§5.2): both objectives OK, required reviews available, and the whole team already uses it. | GitLab: required MR approvals need Premium, dependency scanning needs Ultimate, and nobody in the team knows it. |
| CI / CD               | GitHub Actions, GitLab CI                      | Docs    | -                                                          | **GitHub Actions** | Built into the selected platform, with many ready-made actions (Docker build, PostgreSQL service). | GitLab CI is equivalent but only makes sense with GitLab. |
| Project tracking      | Issues + Projects / Boards, external tool      | Docs    | -                                                          | **GitHub Issues + Projects** | Issues link to branches and PRs, and close automatically on merge (objective 2). | An external tool (Jira, Trello) would split tickets from the code. |
| Container registry    | GHCR, GitLab Registry, Docker Hub, none        | Docs    | -                                                          | **None** | Images are built locally by Docker Compose; no deployment needs a registry yet. | GHCR to reconsider if we deploy images. |
| Dependency / secret scanning | Dependabot, GitLab scanners, OSV-Scanner | Docs | -                                                          | **Dependabot** (+ push protection if the repo is public) | Alerts and update PRs are free on all plans; also covers the persistence stack (SQLAlchemy, asyncpg, Alembic). | GitLab dependency scanning needs Ultimate; OSV-Scanner duplicates Dependabot. |
| Branching strategy    | GitHub Flow, GitFlow, trunk-based              | Default | -                                                          | **GitHub Flow** | One short-lived branch per issue, merged into `main` through a reviewed PR. | - |
| Commit convention     | Conventional Commits, free-form                | Default | -                                                          | **Conventional Commits** | Readable history and a clear format for every member. | - |

---

## 5. Comparison

### 5.1 Criteria weights (1 to 3)

| Criterion                         | Weight |
| --------------------------------- | ------ |
| Security                          | 2      |
| CI / CD                           | 3      |
| Code review & branch protection   | 3      |
| Project tracking                  | 2      |
| Free-tier limits / cost           | 3      |
| Team familiarity                  | 3      |

### 5.2 Grid (score × weight)

| Criterion (weight)                    | GitHub     | GitLab     |
| ------------------------------------- | ---------- | ---------- |
| Security (2)                          | 3 × 2 = 6  | 3 × 2 = 6  |
| CI / CD (3)                           | 4 × 3 = 12 | 3 × 3 = 9  |
| Code review & branch protection (3)   | 4 × 3 = 12 | 3 × 3 = 9  |
| Project tracking (2)                  | 4 × 2 = 8  | 2 × 2 = 4  |
| Free-tier limits / cost (3)           | 3 × 3 = 9  | 4 × 3 = 12 |
| Team familiarity (1)                  | 5 × 3 = 15 | 1 × 3 = 3  |
| **Total (/ 65)**                      | **62**     | **43**     |

| POC objective          | GitHub | GitLab |
| ---------------------- | ------ | ------ |
| 1. Protected repo      | OK (enforced on public repos; private repos need Pro / Team) | OK (`main` protected, but approvals are optional on Free) |
| 2. Ticket → merge flow | OK     | OK     |

---

## 6. Acceptance criteria

- [x] Both candidates attempted the two objectives of §2
- [x] Every layer in §4 has a selected option (or "none", justified)
- [x] Security is a criterion in every sheet
- [x] Branch protection, CI secrets handling and dependency scanning are decided

---

## 7. Log

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
| 2026-12-01, 30 min | GitLab: protected `main`, issue → branch → MR → issue closed, in the web UI | Both objectives OK. Dead end: required MR approvals need Premium, so a review cannot be enforced on Free. |
| 2026-12-01, 30 min | GitHub: branch protection rule on `main`, issue → branch → PR → issue closed, in the web UI | Both objectives OK. Dead end: on the Free plan, branch protection is only enforced on public repos. |

---

## 8. Results

### 8.1 Summary (3-5 lines)

We choose **GitHub** (49/65 against 37 for GitLab). Both platforms passed the two objectives, but only GitHub can require an approving review on the free plan (on a public repo), which is the point of objective 1; GitLab Free leaves approvals optional. GitHub also scores higher on CI, project tracking and team familiarity, and Dependabot gives free dependency alerts and update PRs. GitLab's only advantage is its free tier, which does not cover required approvals or dependency scanning anyway.

### 8.2 Decision

**GitHub + GitHub Actions + Issues / Projects + Dependabot, with GitHub Flow and Conventional Commits.**

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.3 Remaining risks

- If the repo must stay **private** on a free organization, branch protection and secret scanning are not available: we need a public repo, a paid plan, or an organization that already has them (e.g. the school's).
- The school delivery constraint (where the final repo must live, mirror or not) is not confirmed yet.
- CI was not tested in the POC; the GitHub Actions workflow (tests with PostgreSQL, Docker build) must be checked when it is written.
- On a private repo, GitHub Actions minutes are limited on the Free plan.

### 8.4 Next steps

- [ ] Decide the repo visibility (public or private) and check the school's requirements
- [ ] Create the repo with branch protection rules (1 required review, no force-push)
- [ ] Enable Dependabot alerts and version updates
- [ ] Write `CONTRIBUTING.md` (GitHub Flow, Conventional Commits, review rules)
- [ ] Set up the Projects board and issue / PR templates
