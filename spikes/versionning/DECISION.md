# [Spike][Versioning] Versioning platform selection — Decision

> This spike picks **the versioning platform** (Git hosting + CI + project tracking) and ends with **a decision**. The POC is limited to **2 hours** per candidate.
> Each candidate has its own sheet, made from [TEMPLATE.md](TEMPLATE.md), in `spikes/versioning/<technology>/SPIKE.md`.

---

## 1. Question

**Which platform should host AREA's code, run its CI and track its work?**

**Answer:** ...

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

- [ ] **CI / tests**: tests run without manual steps, on success and failure paths.
- [ ] **Docker Compose**: images (server, web client, mobile build) are built reproducibly.
- [ ] **Team workflow**: reviews, issue tracking and a branching strategy are documented.
- [ ] **School delivery**: where the final repo must be delivered (mirror or not).

### 3.2 Selected additional features that affect versioning

- [ ] SEC-DEPS: dependency scanning
- [ ] SYS-SECRETS: secrets management (CI secrets, no secrets in the repo)
- [ ] Other: ...

### 3.3 Team

- **Already known:** ...
- **Unknown:** ...

---

## 4. Layers

> **POC**: the platform (§2). **Docs**: compared from documentation. **Default**: chosen without comparison, simply justified.

| Layer                 | Candidates                                     | Level   | Sheets                                                     | Selected | Why | Why not the others |
| --------------------- | ---------------------------------------------- | ------- | ---------------------------------------------------------- | -------- | --- | ------------------ |
| Platform              | GitHub, GitLab                                 | POC     | [GitHub](github/SPIKE.md), [GitLab](gitlab/SPIKE.md)       |          |     |                    |
| CI / CD               | GitHub Actions, GitLab CI                      | Docs    | -                                                          |          |     |                    |
| Project tracking      | Issues + Projects / Boards, external tool      | Docs    | -                                                          |          |     |                    |
| Container registry    | GHCR, GitLab Registry, Docker Hub, none        | Docs    | -                                                          |          |     |                    |
| Dependency / secret scanning | Dependabot, GitLab scanners, OSV-Scanner | Docs | -                                                          |          |     |                    |
| Branching strategy    | GitHub Flow, GitFlow, trunk-based              | Default | -                                                          |          |     | -                  |
| Commit convention     | Conventional Commits, free-form                | Default | -                                                          |          |     | -                  |

---

## 5. Comparison

### 5.1 Criteria weights (1 to 3)

| Criterion                         | Weight |
| --------------------------------- | ------ |
| Security                          |        |
| CI / CD                           |        |
| Code review & branch protection   |        |
| Project tracking                  |        |
| Free-tier limits / cost           |        |
| Team familiarity                  |        |

### 5.2 Grid (score × weight)

| Criterion (weight)                    | GitHub | GitLab |
| ------------------------------------- | ------ | ------ |
| Security ()                           |        |        |
| CI / CD ()                            |        |        |
| Code review & branch protection ()    |        |        |
| Project tracking ()                   |        |        |
| Free-tier limits / cost ()            |        |        |
| Team familiarity ()                   |        |        |
| **Total**                             |        |        |

| POC objective          | GitHub | GitLab |
| ---------------------- | ------ | ------ |
| 1. Protected repo      |        |        |
| 2. Ticket → merge flow |        |        |

---

## 6. Acceptance criteria

- [ ] Both candidates attempted the two objectives of §2
- [ ] Every layer in §4 has a selected option (or "none", justified)
- [ ] Security is a criterion in every sheet
- [ ] Branch protection, CI secrets handling and dependency scanning are decided

---

## 7. Log

| Time | What was tried | Result / dead end |
| ---- | -------------- | ----------------- |
|      |                |                   |

---

## 8. Results

### 8.1 Summary (3-5 lines)

...

### 8.2 Decision

**...**

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.3 Remaining risks

- ...

### 8.4 Next steps

- [ ] Create the repo with branch protection rules
- [ ] Write `CONTRIBUTING.md` (branching, commits, review rules)
- [ ] Set up the issue board and templates
