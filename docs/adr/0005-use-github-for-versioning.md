# ADR-0005: Use GitHub, GitHub Flow and Conventional Commits for versioning

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Juliette Sistovaris
- **Scope:** versioning

## Context and problem

AREA needs a platform to host its code, run its CI and track its work. The specifications require:

- tests that run in CI **without manual steps**;
- server, web and mobile images **built reproducibly**;
- a documented team workflow: **reviews, issue tracking and a branching strategy**.

The whole team already uses GitHub (repos, pull requests, issues). Nobody has used GitLab.

## Decision drivers

Weighted criteria from the spike (weight 1-3):

- CI / CD (3)
- Code review and branch protection (3)
- Free-tier limits / cost (3)
- Security (2)
- Project tracking (2)
- Team familiarity (1)

## Considered options

Each platform had the same POC: a repository where `main` only accepts reviewed pull / merge requests, and an issue → branch → linked PR → merge flow that closes the issue automatically.

### Option 1: GitHub (52 / 65)

- **Pros:** both objectives OK. It can require an approving review on the Free plan (public repositories). Issues and Projects link to branches and PRs. GitHub Actions has many ready-made actions (Docker build, PostgreSQL service). Dependabot alerts and update PRs are free. The whole team already uses it.
- **Cons:** on the Free plan, branch protection and secret scanning only apply to **public** repositories. GitHub Actions minutes are limited on private repositories.

### Option 2: GitLab (41 / 65)

- **Pros:** a more generous free tier. Integrated CI.
- **Cons:** required MR approvals need Premium, so a review cannot be enforced on Free. Dependency scanning needs Ultimate. Nobody on the team knows it.

## Decision

We use **GitHub**, because only GitHub can enforce a review on its free plan, and it leads on CI, project tracking and team familiarity.

| Layer | Choice | Why |
| ----- | ------ | --- |
| Platform | **GitHub** | Highest score; required reviews available on Free (public repo). |
| CI / CD | **GitHub Actions** | Built into the platform; ready-made actions for Docker and PostgreSQL. |
| Project tracking | **GitHub Issues + Projects** | Issues link to branches and PRs (see [ADR-0004](0004-use-github-projects-and-kanban-for-organisation.md)). |
| Dependency / secret scanning | **Dependabot** (+ push protection if the repo is public) | Free on all plans; covers the back-end, persistence and web stacks. |
| Container registry | **None** | Docker Compose builds images locally; no deployment needs a registry yet. GHCR if that changes. |
| Branching strategy | **GitHub Flow** | One short-lived branch per issue, merged through a reviewed PR. |
| Commit convention | **Conventional Commits** | A readable history with the same format for every member. |

Repository rules: branch protection on the main branch with **1 required review** and **no force-push**.

## Consequences

### Positive

- Code, CI, reviews, issues and dependency alerts live on one platform the team already knows.
- Every change goes through a reviewed PR linked to its issue, which documents each member's contribution.

### Negative

- **Repository visibility is not decided.** A private repository on a free organisation has no branch protection or secret scanning. We need a public repository, a paid plan or the school's organisation.
- The school's delivery constraint (where the final repository lives, mirror or not) is not confirmed. Mirroring does not copy issues or projects.
- CI was not tested in the POC. The GitHub Actions workflow (tests with PostgreSQL, Docker build) must be checked when it is written.
- **GitHub Flow merges into `main`, but the team currently merges into `dev`** ([ADR-0004](0004-use-github-projects-and-kanban-for-organisation.md)). We have to pick one model, or document `dev` as an integration branch, in `CONTRIBUTING.md`.

### Neutral

- Branch and commit naming rules (prefixes such as `feature/`, scopes such as `feat(spike/backend)`) still have to be written in `CONTRIBUTING.md`.

## Links

- Evidence: [spikes/versionning/DECISION.md](../../spikes/versionning/DECISION.md), [GitHub sheet](../../spikes/versionning/github/SPIKE.md), [GitLab sheet](../../spikes/versionning/gitlab/SPIKE.md)
- Related: [ADR-0004](0004-use-github-projects-and-kanban-for-organisation.md)
