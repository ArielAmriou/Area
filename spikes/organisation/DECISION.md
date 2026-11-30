# [Spike][Organisation] Project organisation tool selection — Decision

> This spike settles **the tool we use to organise the project** and ends with **a decision**, not a finished workspace. The evaluation is limited to **2 hours** per candidate.
> Each evaluated tool has its own sheet, made from [TEMPLATE.md](TEMPLATE.md), in `spikes/organisation/<tool>/SPIKE.md`.
> This document feeds the Milestone 1 deliverable: *the project management method and the various tools the team has chosen*.

---

## 0. Metadata

| Field            | Value                                               |
| ---------------- | --------------------------------------------------- |
| Owner            | Leroy Antoine                                       |
| POC timebox      | **2h** per candidate                                |
| Date             | `2026-11-30`                                        |
| Status           | Done                                                |
| Issue / ticket   | #54 (comparison: #57)                               |

---

## 1. Question

**Which tool should we use to organise the AREA project (plan the tasks, assign them and follow their progress), and with which method?**

---

## 2. POC objectives

Every candidate is evaluated on the **same three things**, so the comparison is fair:

| # | Objective                    | What it must do                                                                                              |
| - | ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 1 | **Backlog + board**          | Create a task with a description, an assignee, a priority and a status, then see it on a shared board.       |
| 2 | **Link a task to the code**  | Link a task to the branch or pull request that implements it, and navigate from one to the other.            |
| 3 | **Automatic status update**  | The task status follows the development work, without editing the task by hand.                              |

Out of the POC: paid plans, custom automation scripts, team chat tools.

---

## 3. Context

### 3.1 Requirements that constrain the organisation tool

> Source: `docs/specifications/area-project.pdf`. Checked: the ones the choice must specifically address.

- [x] **Task breakdown**: the whole project is split into tasks; every task is actionable, scheduled, assigned and has its dependencies identified.
- [x] **Method and tools**: the project management method and the chosen tools are delivered at Milestone 1.
- [x] **Final planning**: the final planning artifacts reflect what actually happened.
- [x] **Plan changes**: changes are explained with the evidence that caused them.
- [x] **Individual contribution**: every member explains their own contribution; the repository history supports that explanation.

### 3.2 Team

- **Tools already known:** the whole team masters GitHub Projects. Team mastery of Notion is low (2/5, against 5/5 for GitHub Projects).
- **What we don't know:** whether Notion's GitHub integration works for our repository (not tested).

---

## 4. Layers and evaluation level

> - **POC**: evaluated with the three objectives of §2. One sheet per candidate.
> - **Docs**: secondary needs, compared from the sheets and documentation.

| Layer                        | Candidates                                      | Level | Sheets | Selected | Why (1 sentence) | Why not the others |
| ---------------------------- | ----------------------------------------------- | ----- | ------ | -------- | ---------------- | ------------------ |
| Task tracking and planning   | GitHub Projects, Notion                         | POC   | [GitHub Projects](github_project/SPIKE.md), [Notion](notion/SPIKE.md) | **GitHub Projects** | The whole team masters it and it is part of the platform that hosts our code. | Notion adds a second tool next to GitHub, and our imported copy does not sync. |
| Link with the code           | GitHub native links, Notion GitHub property     | POC   | Same sheets | **GitHub native links** | Our pull requests are already linked to our issues. | The Notion property needs extra setup and was not tested. |
| Status automation            | GitHub built-in workflows, Notion auto-update   | POC   | Same sheets | **GitHub built-in workflows** | They are enabled on our board and need no script. | Notion auto-update was not tested. |
| Technical documentation      | Markdown in the repository, Notion pages        | Docs  | Same sheets | **Markdown in the repository** | It is versioned with the code and can be reviewed in pull requests. | Notion is better for writing, but would move documents out of the code review flow. |

---

## 5. Comparison

### 5.1 Criteria weights

> The specifications require relevant criteria **including security**. Weights from 1 to 3, applied to the scores of the sheets.

| Criterion                       | Weight | Why this weight |
| ------------------------------- | ------ | --------------- |
| Practical to use                | 3      | Used every day by every member |
| Easy to understand              | 2      | Limits the time lost learning the tool |
| Team mastery                    | 3      | The project is short: the team must be efficient from the start |
| Version control integration     | 3      | Tasks must stay connected to the code |
| Workflow automation             | 2      | Keeps the board accurate with less manual work |
| Planning and tracking           | 3      | Milestone 1 requires a scheduled and assigned task breakdown with dependencies |
| Progress visibility             | 2      | Useful to follow the milestones |
| Traceability                    | 3      | Supports the explanation of each member's contribution |
| Collaboration                   | 1      | Discussions can also happen outside the tool |
| Documentation support           | 2      | Technical documents can also live in the repository |
| Security and access control     | 3      | Security is a criterion required by the specifications |
| Cost and free plan limits       | 2      | We want to stay on a free plan |
| Setup and maintenance           | 1      | Mostly a one-time effort |

### 5.2 Grid

> Scores copied from the sheets × weights.

**Layer: Task tracking and planning**

| Criterion (weight)                  | GitHub Projects  | Notion           |
| ----------------------------------- | ---------------- | ---------------- |
| Practical to use (3)                | 5 × 3 = 15      | 4 × 3 = 12      |
| Easy to understand (2)              | 5 × 2 = 10      | 4 × 2 = 8       |
| Team mastery (3)                    | 5 × 3 = 15      | 2 × 3 = 6       |
| Version control integration (3)     | 5 × 3 = 15      | 2 × 3 = 6       |
| Workflow automation (2)             | 4 × 2 = 8       | 3 × 2 = 6       |
| Planning and tracking (3)           | 4 × 3 = 12      | 4 × 3 = 12      |
| Progress visibility (2)             | 4 × 2 = 8       | 4 × 2 = 8       |
| Traceability (3)                    | 5 × 3 = 15      | 2 × 3 = 6       |
| Collaboration (1)                   | 4 × 1 = 4       | 5 × 1 = 5       |
| Documentation support (2)           | 3 × 2 = 6       | 5 × 2 = 10      |
| Security and access control (3)     | 4 × 3 = 12      | 3 × 3 = 9       |
| Cost and free plan limits (2)       | 4 × 2 = 8       | 2 × 2 = 4       |
| Setup and maintenance (1)           | 5 × 1 = 5       | 2 × 1 = 2       |
| **Total (out of 150)**              | **133**          | **94**           |
| Unweighted average (out of 5)       | 4.4              | 3.2              |

### 5.3 Reading the results

- **GitHub Projects leads** on daily use, team mastery, link with the code, automation, traceability, security, cost and setup.
- **Notion leads** on collaboration and documentation: it is clearly the better writing space.
- **The two are equal** on planning and tracking, and on progress visibility.
- **The result does not depend on the weights:** without them, GitHub Projects still comes first (4.4 against 3.2).
- **Limits of the comparison:** the GitHub Projects sheet relies on our existing board and the team's experience. In the Notion POC, the backlog was imported, but the native GitHub link and the automatic status update were not tested.

---

### 5.4 Project management method

> Compared from their general principles; no POC.

| Method    | Principle | Fit for our team |
| --------- | --------- | ---------------- |
| **Kanban** (selected) | Continuous flow of tasks across the columns of a board | Matches our board and its status columns; simple to follow |
| Scrum     | Fixed-length sprints, defined roles and ceremonies | More structure and ceremonies than we want; our board does not use iterations |
| Waterfall | Sequential phases, planned in advance | Hard to adapt, while the specifications expect plan changes |

**Selected: Kanban, with a weekly team meeting.** Tasks move across the board (`Backlog`, `Ready`, `In progress`, `pushed`, `In review`, `Done`). Priorities and milestones guide what to do next, and the team meets every week.

---

## 6. Acceptance criteria

- [x] Every candidate is assessed on the three objectives of §2, with the limits of the tests stated (§5.3)
- [x] Every layer in §4 has a selected tool
- [x] One sheet per candidate and a filled grid (§5.2)
- [x] Security is one of the criteria in every sheet
- [x] Remaining risks and unknowns are listed
- [x] Follow-up actions are listed (§8.5)
- [x] Results shared with the team (daily / meeting / PR of this file)

---

## 7. Log

> Including dead ends (material for the post-mortem).

| Date         | What was tried | Result / dead end |
| ------------ | -------------- | ----------------- |
| `2026-11-30` | Review of our GitHub Projects board | Board, table and roadmap views and built-in workflows in place; pull requests linked to issues. |
| `2026-11-30` | Closing issues by merging pull requests into `dev` | `dev` is not the default branch: merging does not close the issue by itself. Moving the card to `Done` closes it. |
| `2026-11-30` | Copy of the GitHub backlog into Notion | 51 items imported through a manual TSV export. Assignees imported as tags. |
| `2026-11-30` | Keeping the Notion copy up to date | The imported copy does not sync; the native GitHub integration was not tested. |

---

## 8. Results

### 8.1 Summary

We choose **GitHub Projects** (133/150, against 94/150 for Notion). The whole team already masters it, and tasks, pull requests and reviews stay on the same platform. Notion is better for documentation, but not enough to justify a second tool next to GitHub. Technical documents stay as Markdown files in the repository. We follow a Kanban method with a weekly team meeting.

### 8.2 Selected tools

| Layer                      | Tool                                        | Plan / version |
| -------------------------- | ------------------------------------------- | -------------- |
| Task tracking and planning | GitHub Projects with GitHub Issues          | GitHub Free |
| Link with the code         | Linked pull requests                        | Built in |
| Status automation          | GitHub Projects built-in workflows          | Built in |
| Technical documentation    | Markdown files in the repository            | — |

### 8.3 Remaining risks and unknowns

- **Issue closing:** after a merge into `dev`, the issue card must be moved to `Done`. If forgotten, the board is no longer accurate.
- **Task dependencies:** required by the specifications, but not evaluated in either sheet. How we record them must be checked and agreed.
- **Scheduling:** the board has `Start date` and `Target date` fields; whether every task has them filled in was not checked.
- **Access for the evaluation:** the board is private.
- **Mirror repository:** mirroring the code does not copy the issues or the project.
- **Meeting notes:** GitHub Projects is less comfortable for free-form documents.

### 8.4 Decision

**GitHub Projects is the project organisation tool for AREA.**

> **Approved by:** the AREA team on `2026-11-30`

A decision can be revised later if evidence invalidates it: document the change, its reason and its consequences.

### 8.5 Next steps

- Link every pull request to its issue, and move the issue card to `Done` after the merge into `dev`.
- Follow the progress of the tasks on the board during the weekly meeting.
- Check that every task is assigned and scheduled, and identify its dependencies.
- Give the evaluators access to the board, or prepare a demo.

---

## Reminders

- **2-hour evaluation per candidate, no more.**
- **No gold-plating**: the decision is the deliverable.
- **No decision = failed spike.**
- **Everything must be demonstrable**: the evaluator can ask to prove any claim live.
