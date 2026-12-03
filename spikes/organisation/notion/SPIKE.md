# Notion — Organisation spike

> Recap sheet for **one** tool evaluated during the organisation spike.
> Location: `spikes/organisation/notion/SPIKE.md`.
> All sheets use the same objectives and criteria, so the tools can be compared.

---

## Identity

| Field               | Value                                                        |
| ------------------- | ------------------------------------------------------------ |
| Tool                | Notion                                                       |
| Type                | All-in-one workspace (docs + databases with board/table/timeline views) |
| Plan evaluated      | Free (Education Plus considered, see *Cost*)                 |
| Evaluated by        | @leroy-antoine                                               |
| Date                | `2026-11-30`                                                 |
| Time spent          | 30min                                                        |

---

## Overview

Notion is a workspace where pages (documents) and databases live side by side. A database can be shown as a table, a kanban board, a timeline, a calendar or a chart, and each row is itself a page that can hold a full description, comments and sub-pages.

We are considering it for AREA because it could hold **both** the task board and the project documentation (ADRs, spike comparison docs, meeting notes) in one place, instead of splitting them between GitHub Projects and a separate wiki. The main question is whether it stays close enough to the code, since all our work happens on GitHub (`ArielAmriou/Area`).

---

## POC objectives

### 1. Backlog + board

- **Goal:** create a task with a description, an assignee, a priority and a status, then see it on a board the whole team can access.
- **How it was done:** we created an `Area` database and imported the 51 items of our GitHub Project (issues and PRs, exported as TSV). Custom properties: `Status` (Backlog / Ready / In progress / pushed / In review / Done), `Priority` (P0–P2), `Size` (XS–L), `Assignees`, `Type` (Issue / Pull request), `Ref` (#number), `GitHub` (URL), `Linked pull requests`, `Sub-issues progress`. A `Board` view groups the cards by `Status` and sorts them by priority, so it looks like our GitHub board.
- **Result:** OK
    - Small caveat: assignees were imported as tags (GitHub logins), because a `Person` property only accepts members of the Notion workspace. Once everyone joins the workspace, this becomes a real `Person` field with notifications.

### 2. Link a task to the code

- **Goal:** link a task to the branch or pull request that implements it, and navigate from one to the other.
- **How it was done:** in the POC, each card stores the GitHub URL of its issue/PR (manual link, works both ways only from Notion → GitHub). Notion also offers a native **GitHub Pull Requests** property: the database needs a prefixed **Unique ID** property (e.g. `AREA-12`), then either the ID is written in the PR title/description or the PR URL is pasted into the property. Notion then adds a backlink on the GitHub side. Requires connecting each member's GitHub account to Notion.
- **Result:** With effort
    - Not native to the code like GitHub Projects: it needs the GitHub connection, a Unique ID property and the habit of putting the ID in every PR.
    - The native property was documented but **not yet tested** in the POC (next step: add `Unique ID` + `GitHub Pull Requests` to the `Area` database).

### 3. Automatic status update

- **Goal:** the task status follows the development work (e.g. it moves to "Done" when the pull request is merged), without editing the task by hand.
- **How it was done:** the GitHub Pull Requests property has an **Auto-update** setting that maps PR states (opened, in review, merged) to values of the `Status` property. Alternative: a GitHub Action (e.g. `gh-notion`) using a Notion integration token. In the POC, our imported copy does **not** sync: statuses were frozen at import time.
- **Result:** With effort
    - Only works for tasks linked to a PR through the property above; issues themselves are not synced back.
    - Not yet tested end to end in the POC.

---

## Fit with the project needs

### 1. Planning and milestones

- **Need:** split the project into tasks, group them by milestone or iteration, and see deadlines.
- **Question:** does the tool provide milestones, iterations and a timeline view?
- **Answer:** Timeline and calendar views are built in, as soon as tasks have a date property. Milestones and iterations are not native concepts: they are modelled with a `Select` or a relation to a "Milestones"/"Sprints" database (Notion's Projects & Tasks template provides sprints). GitHub milestones are not imported.  **Result:** With effort

### 2. Team workload and progress

- **Need:** know who is working on what, what is blocked and how far along the project is.
- **Question:** can we filter by member and status, and get progress charts?
- **Answer:** Yes: filters and groupings by assignee/status per view, "My tasks" views, and chart views (bar, donut…) on a database. Sub-task progress can be computed with relations + rollups. The Free plan limits the number of charts.  **Result:** OK

### 3. Traceability and evidence

- **Need:** show during reviews how the work was organised, who did what and when.
- **Question:** is there a history linking tasks, discussions and code changes?
- **Answer:** Each page keeps comments and a version history, and created/edited time and author can be shown as properties. But the history is limited on the Free plan (7 days of page history), and the link to commits/PRs only exists if the GitHub integration is set up. The code history itself stays on GitHub.  **Result:** With effort

### 4. Documentation and decisions

- **Need:** keep technical decisions, meeting notes and documentation findable.
- **Question:** where do documents live, and can they be linked to tasks?
- **Answer:** This is Notion's main strength: pages with rich formatting, a database of ADRs or meeting notes, full-text search, and relations or `@mentions` between a document and the tasks it concerns. However, our docs are currently Markdown files in the repo (spikes, ADRs): keeping them in Notion would duplicate or move them out of the code review flow.  **Result:** OK

---

## Security

- **Access control (roles, visibility, removing a member):** workspace owner / member / guest roles, and per-page sharing (full access, edit, comment, view). Guests only see the pages they are invited to. Teamspaces and permission groups exist; finer database permissions are on paid plans. Removing a member is done from the workspace settings.
- **Account protection (2FA, SSO):** two-step verification (authenticator app or SMS) is available on all plans but is optional per user, so we must require it in the team rules. SAML SSO and SCIM are Enterprise-only (not relevant for us).
- **Data location, ownership and export:** data is hosted by Notion on AWS (not self-hostable). Pages and databases can be exported to Markdown/CSV, HTML or PDF; a full workspace export is available. The data remains ours, but we depend on a third-party SaaS.
- **Third-party integrations and tokens needed (permissions granted):** the GitHub connection requires each member to authorize Notion on their GitHub account; the workspace-level sync requires a Notion workspace owner and a GitHub organisation admin (our repo is on a personal account, so this may not apply). A GitHub Action alternative would need a Notion integration secret stored in the repo secrets, with access limited to the `Area` database.

---

## Scores

| Criterion                          | What is evaluated                                                  | Score | Comment |
| ---------------------------------- | ------------------------------------------------------------------ | ----- | ------- |
| Practical to use                   | Daily actions (create, update, find a task) are quick              | 4     | Fast to create and drag cards; search is good. Needs a second tool open next to GitHub. |
| Easy to understand                 | A member can use it without training; clear concepts and interface | 4     | Boards are intuitive; properties, relations and rollups take some learning. |
| Team mastery                       | The team already knows and uses the tool                           | 2     | Little used by the team, and rarely as a development tracker. |
| Version control integration        | Links with commits, branches and pull requests                     | 2     | Possible via the GitHub PR property, but indirect; issues are not synced. |
| Workflow automation                | Statuses and items update without manual work                      | 3     | PR-based auto-update and database automations exist, but need setup and discipline. |
| Planning and tracking              | Views, custom fields, priorities, milestones, iterations, roadmap  | 4     | Very flexible views and fields; milestones/sprints must be built by hand. |
| Progress visibility                | Charts, filters, workload per member                               | 4     | Filters, groupings and charts per view (chart count limited on Free). |
| Traceability                       | History of tasks, decisions and related code changes               | 2     | Short history on Free; code traceability depends on the integration. |
| Collaboration                      | Comments, mentions, notifications, concurrent editing              | 5     | Real-time editing, comments, mentions, notifications. |
| Documentation support              | Writing and organising notes and documentation                     | 5     | Best-in-class for ADRs, meeting notes and wikis. |
| Security and access control        | Roles, visibility, account protection                              | 3     | Good page-level sharing and 2FA; 2FA not enforceable and SSO is Enterprise-only. |
| Cost and free plan limits          | The features we need are available at no cost                      | 2     | Free plan with 2+ members has a block limit, 10 guests, 5 MB uploads, 7-day history. Free Education Plus is limited to 1 member (others as guests); the student org plan requires an application. |
| Setup and maintenance              | Effort to configure the tool and keep it up to date                | 2     | Schema, views and GitHub link to configure; data duplicated with GitHub if both are used. |

---

## Strengths / weaknesses

| Strengths | Weaknesses |
| --------- | ---------- |
| Tasks and documentation (ADRs, spikes, meeting notes) in one place | Not where the code lives: a second source of truth next to GitHub |
| Very flexible databases: board, table, timeline, calendar, charts | GitHub link is indirect (Unique ID in PRs, account connection); issues are not synced |
| Excellent writing and real-time collaboration | Milestones, iterations and sub-issues must be modelled by hand |
| Easy to import an existing backlog (CSV/TSV) | Free plan limits for a 4-person team (blocks, history, guests, uploads) |
| Fine-grained page sharing, 2FA available on all plans | Copy does not stay in sync with GitHub; risk of outdated statuses |

---

## POC

- **Workspace / board:** [Area (Notion)](https://app.notion.com/p/42887dbec6b0812d8c3ac926d8323013) — `Board` view
- **How to reproduce:**
    1. **Backlog + board:** in GitHub Projects, export the view as TSV (*view menu ▾ → Export view data*). In Notion, create a database with the properties listed in objective 1, import the rows, then add a *Board* view grouped by `Status`. Open any card to add a description, an assignee and a priority.
    2. **Link to the code:** add a `Unique ID` property with a prefix (e.g. `AREA`) and a `GitHub Pull Requests` property, connect your GitHub account, then open a PR whose title contains the task ID (e.g. `AREA-12`). The PR appears on the task, and a link back to Notion appears on GitHub.
    3. **Automatic status:** in the `GitHub Pull Requests` property, enable *Auto-update* on `Status` (e.g. PR open → In progress, review → In review, merged → Done), then merge the PR and check that the card moves to *Done*.
- **Dead ends encountered:**
    - GitHub Projects (v2) data is not reachable from the GitHub REST API without an organisation/project-scoped token, and the page cannot be scraped: we had to go through the manual TSV export.
    - The export option is in the **view** menu (▾ next to the view name), not in the project's `…` menu.
    - Assignees could not be mapped to Notion users (members not in the workspace), so they were imported as tags.
    - The imported copy is a snapshot: without the GitHub integration, statuses stop matching GitHub as soon as work continues.