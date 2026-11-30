# ADR-0004: Use GitHub Projects and Kanban to organise the project

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Leroy Antoine
- **Scope:** organisation

## Context and problem

We need a tool to plan the tasks, assign them and follow their progress, and a method to work with it. The specifications require:

- the whole project split into tasks that are **actionable, scheduled, assigned, with their dependencies identified**;
- the method and tools delivered at **Milestone 1**;
- final planning that reflects what actually happened, with **plan changes explained**;
- each member's **individual contribution** supported by the repository history.

The whole team masters GitHub Projects (5/5). Its mastery of Notion is low (2/5).

## Decision drivers

Weighted criteria from the spike (weight 1-3):

- Practical to use, team mastery, version control integration, planning and tracking, traceability, security and access control (3)
- Easy to understand, workflow automation, progress visibility, documentation support, cost and free plan limits (2)
- Collaboration, setup and maintenance (1)

## Considered options

Each tool was evaluated on the same three objectives: a backlog and a board, a task linked to its code, and a status that updates automatically.

### Option 1: GitHub Projects with GitHub Issues (133 / 150)

- **Pros:** already in use and mastered by the whole team. Pull requests are linked to their issues natively. The built-in workflows update statuses without any script. Board, table and roadmap views. Free, and on the same platform and access control as the code.
- **Cons:** less comfortable for free-form documents. Merging into `dev` (not the default branch) does not close the issue by itself.

### Option 2: Notion (94 / 150)

- **Pros:** the better writing and collaboration space.
- **Cons:** a second tool next to GitHub. The imported backlog (51 items, via a manual TSV export) does not sync. The native GitHub integration and the automatic status update were not tested. Free plan limits apply.

## Decision

We use **GitHub Projects with GitHub Issues**, following a **Kanban** method with a weekly team meeting. GitHub Projects wins on every criterion tied to the code, and still wins without the weights (4.4 against 3.2 out of 5).

| Layer | Choice | Why |
| ----- | ------ | --- |
| Task tracking and planning | **GitHub Projects + GitHub Issues** (Free) | Mastered by the team; tasks, pull requests and reviews on one platform. |
| Link with the code | **Linked pull requests** | Built in, already used. |
| Status automation | **GitHub Projects built-in workflows** | Enabled on the board, no script needed. |
| Technical documentation | **Markdown in the repository** (including these ADRs) | Versioned with the code and reviewed in pull requests. |
| Method | **Kanban** + weekly meeting | Matches the board: `Backlog` → `Ready` → `In progress` → `pushed` → `In review` → `Done`. Scrum brings more ceremonies than we need; Waterfall handles plan changes badly. |

## Consequences

### Positive

- Issues, pull requests and commits link each task to its code and its author, which supports each member's explanation of their contribution.
- No new tool to learn, pay for or secure.
- The board shows progress for the weekly meeting and the milestones.

### Negative

- **Issue closing is manual:** after a merge into `dev`, the card must be moved to `Done`. If someone forgets, the board is wrong.
- **Task dependencies and scheduling were not evaluated.** We still have to agree how dependencies are recorded and check that `Start date` / `Target date` are filled in for every task.
- The board is private, so the evaluators need access, or a demo has to be prepared.
- Mirroring the repository does not copy the issues or the project.
- Meeting notes and free-form documents are less comfortable than in Notion.

### Neutral

- Notion remains possible for personal notes, but it is not a source of truth.

## Links

- Evidence: [spikes/organisation/DECISION.md](../../spikes/organisation/DECISION.md), [GitHub Projects sheet](../../spikes/organisation/github_project/SPIKE.md), [Notion sheet](../../spikes/organisation/notion/SPIKE.md)
- Related: [ADR-0000](0000-record-architecture-decisions.md)
