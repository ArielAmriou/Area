# GitHub Projects — Organisation spike

> Recap sheet for GitHub Projects, made from [TEMPLATE.md](../TEMPLATE.md).
> The comparison and final choice are made in [DECISION.md](../DECISION.md).

---

## Identity

| Field               | Value                                                             |
| ------------------- | ----------------------------------------------------------------- |
| Tool                | GitHub Projects (with GitHub Issues and pull requests)            |
| Type                | Project management tool built into GitHub                         |
| Plan evaluated      | GitHub Free (limits below are those of this plan)                 |
| Evaluated by        | Leroy Antoine                                                     |
| Date                | `2026-11-30`                                                      |
| Time spent          | 30min                                                             |

---

## Overview

GitHub Projects is the planning tool built into GitHub. A project gathers issues, pull requests and draft items, and displays them as a table, a kanban board or a roadmap, with custom fields. Issues hold the tasks and their discussions.

We are considering it for AREA because our code is already hosted on GitHub: tasks, code and reviews are in the same place, with the same accounts. **The whole team already masters it**, so there is nothing new to learn or to install.

---

## POC objectives

### 1. Backlog + board

- **Goal:** create a task with a description, an assignee, a priority and a status, then see it on a board the whole team can access.
- **How it was done:** the task is an issue (Markdown description, checklists, labels, assignees) added to the project. `Status` and a custom single-select `Priority` field are set in the project. The same items can be shown as a board grouped by status or as a filterable table.
- **Result:** OK

### 2. Link a task to the code

- **Goal:** link a task to the branch or pull request that implements it, and navigate from one to the other.
- **How it was done:** native, no integration to install. Writing a keyword such as `Closes #12` in the description of a pull request that targets the default branch links it to the issue. A link can also be added by hand from the interface, and a branch can be created directly from an issue. Mentioning `#12` in a commit or a comment adds a reference to the issue history.
- **Result:** OK

### 3. Automatic status update

- **Goal:** the task status follows the development work, without editing the task by hand.
- **How it was done:** with built-in workflows, no script. On our board, merged pull requests appear as `Done`, and moving an issue card to `Done` closes the issue (`Auto-close issue`).
- **Limit:** we merge pull requests into `dev`, while the default branch of the repository is `main`. Merging into `dev` therefore does not close the linked issue by itself: its card has to be moved to `Done`. GitHub's native closing on merge applies to the default branch.
- **Result:** With effort

---

## Evidence from our project

> Board: [Area](https://github.com/users/ArielAmriou/projects/13) (private: access is required). Figures read on `2026-11-30`; they change as the project goes on.

| What we observed | Figure |
| ---------------- | ------ |
| Items on the board (issues and pull requests) | 51 |
| Views | 5: 2 boards, 2 tables, 1 roadmap |
| Status columns | `Backlog`, `Ready`, `In progress`, `pushed`, `In review`, `Done` |
| Planning fields | include `Priority`, `Size`, `Estimate`, `Start date`, `Target date` |
| Built-in workflows enabled | 7, including `Auto-add to project`, `Auto-close issue`, `Pull request linked to issue` and `Pull request merged` |
| Issues in the repository | 41, of which 11 closed |
| Issues with an assignee | 33 of 41 |
| Issues in a milestone (`Plan`) | 30 of 41 |
| Pull requests merged into `dev` with a linked issue (#42, #43, #45, #47, #48, #49, #51, #52) | 8 |
| Closed issues recorded as closed by the project (`ProjectV2`) in their history | 11 of 11 |

---

## Fit with the project needs

### 1. Planning and milestones

- **Need:** split the project into tasks, group them by milestone or iteration, and see deadlines.
- **Question:** does the tool provide milestones, iterations and a timeline view?
- **Answer:** yes. Repository milestones group issues and have a due date, sub-issues split large tasks, and projects offer an iteration field (not used on our board) and a roadmap view.  **Result:** OK

### 2. Team workload and progress

- **Need:** know who is working on what, what is blocked and how far along the project is.
- **Question:** can we filter by member and status, and get progress charts?
- **Answer:** views can be filtered and grouped by assignee, status or any custom field. Project Insights provides current charts (e.g. items per assignee) and historical ones (e.g. burn up). Insights does not track archived or deleted items. Blocked tasks need a convention (status or label) to stay visible.  **Result:** OK

### 3. Traceability and evidence

- **Need:** show during reviews how the work was organised, who did what and when.
- **Question:** is there a history linking tasks, discussions and code changes?
- **Answer:** the issue timeline shows assignments, comments, references from commits and linked pull requests. From an issue, we can reach the discussion, the review, the code diff and the checks. This is its main advantage for us.  **Result:** OK

### 4. Documentation and decisions

- **Need:** keep technical decisions, meeting notes and documentation findable.
- **Question:** where do documents live, and can they be linked to tasks?
- **Answer:** technical documents and decisions can be Markdown files in the repository, versioned and reviewed like code (as our spikes are), and linked from issues. This is less comfortable than a dedicated workspace for meeting notes or free-form pages: there is no real-time co-editing of these files. Wikis and Discussions exist, but were not evaluated.  **Result:** With effort

---

## Security

- **Access control (roles, visibility, removing a member):** a project has its own visibility (public or private) and access roles, separate from those of the repository: both must be checked when a member joins or leaves. Seeing an item still requires access to the repository it comes from.
- **Account protection (2FA, SSO):** the project uses the GitHub accounts of the team, protected by GitHub two-factor authentication. No extra account or password is created. SSO depends on higher plans and was not evaluated.
- **Data location, ownership and export:** data is hosted by GitHub. Issues and project items are accessible through the GitHub API. Git history does not contain them: cloning or mirroring the repository **does not copy issues or the project**, including to our mirror repository.
- **Third-party integrations and tokens needed (permissions granted):** none for the linking and the built-in workflows, so no third party gets access to our code. Custom automation with GitHub Actions needs extra credentials: the default `GITHUB_TOKEN` cannot access projects, so a GitHub App or a personal access token is required, to be limited to the necessary permissions and stored as a secret.

---

## Scores

> From 1 (poor) to 5 (excellent). Same criteria for every candidate.

| Criterion                          | Score | Comment                                                                                     |
| ---------------------------------- | ----- | ------------------------------------------------------------------------------------------- |
| Practical to use                   | 5     | Tasks, code and reviews in one place; no context switching                                  |
| Easy to understand                 | 5     | Simple concepts (issues, fields, views) in an interface the team already uses               |
| Team mastery                       | 5     | The whole team masters it                                                                   |
| Version control integration        | 5     | Native links between issues, branches, commits and pull requests                            |
| Workflow automation                | 4     | Built-in workflows, no script; with merges into `dev`, issue cards must be moved to `Done`  |
| Planning and tracking              | 4     | Board, table, roadmap, custom fields, milestones; enough for our needs                      |
| Progress visibility                | 4     | Filters and Insights charts; archived and deleted items are not tracked                     |
| Traceability                       | 5     | A task leads to its discussion, pull request, review and code changes                       |
| Collaboration                      | 4     | Comments, mentions, reviews and notifications; not designed for co-writing documents        |
| Documentation support              | 3     | Versioned Markdown fits technical docs, less so meeting notes and free-form pages           |
| Security and access control        | 4     | Existing accounts and no third party; project and repository access are managed separately  |
| Cost and free plan limits          | 4     | Covers our needs at no cost; only one auto-add workflow on GitHub Free                      |
| Setup and maintenance              | 5     | Nothing to install or synchronise; default workflows work out of the box                    |

**Average (unweighted): 4.4 / 5**

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Already mastered by the whole team | Weak for free-form documentation and meeting notes |
| Same platform as our version control and code reviews | Merging into `dev` does not close the linked issue by itself |
| Moving a card to `Done` closes the issue; built-in workflows, no script | Relies on the team keeping the board up to date |
| Full traceability from a task to the code | Only one auto-add workflow on GitHub Free, and it does not add existing items retroactively |
| Board, table and roadmap views on the same data | Advanced automation needs GitHub Actions and a dedicated token |
| No extra account, tool or synchronisation to maintain | Tied to GitHub: issues and the project are not part of the Git repository or its mirror |

---

## Conclusion

**GitHub Projects is the tool we will use to organise AREA.** The whole team already masters it, it is part of the platform that hosts our code, and our pull requests are already linked to our tasks. Its main weaknesses are free-form documentation, for which we keep technical documents and decisions as Markdown files in the repository, and issue closing, which does not follow a merge into `dev` by itself.

The team follows two rules: **every pull request is linked to its issue**, and **once it is merged into `dev`, the issue card is moved to `Done`**, which closes the issue.

---

## POC

- **Workspace / board:** [Area](https://github.com/users/ArielAmriou/projects/13) (private)
- **How to reproduce:**
  1. Create an issue, assign it, add it to the project and set its `Status` and `Priority`.
  2. Create a branch from the issue, commit and push.
  3. Open a pull request towards `dev` and link it to the issue from the interface: we can navigate from one to the other.
  4. Merge the pull request, then move the issue card to `Done`: the issue is closed.
- **Dead ends encountered:** merging a linked pull request into `dev` does not close the issue by itself, because `dev` is not the default branch. Workaround: move the issue card to `Done`.

---

## References

- [Using the built-in automations](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-built-in-automations)
- [Linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)
- [Adding items automatically](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/adding-items-automatically)
- [About Insights for Projects](https://docs.github.com/en/issues/planning-and-tracking-with-projects/viewing-insights-from-your-project/about-insights-for-projects)
- [Automating Projects using Actions](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions)
