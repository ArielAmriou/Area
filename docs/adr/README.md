# Architecture Decision Records

This folder records the significant architecture decisions of AREA, one decision per file. Why and how: [ADR-0000](0000-record-architecture-decisions.md). New ADRs start from [template.md](template.md).

The detailed evidence (POCs, scoring grids, logs) lives in the spikes under [`spikes/`](../../spikes/). The ADRs summarise them and link back.

## Index

| ADR | Title | Scope | Status | Date |
| --- | ----- | ----- | ------ | ---- |
| [0000](0000-record-architecture-decisions.md) | Record architecture decisions | organisation | Accepted | 2026-12-01 |
| [0001](0001-use-python-fastapi-backend-stack.md) | Use Python and FastAPI as the back-end stack | backend | Accepted | 2026-11-30 |
| [0002](0002-use-postgresql-persistence-stack.md) | Use PostgreSQL, SQLAlchemy and Alembic as the persistence stack | persistence | Accepted | 2026-11-30 |
| [0003](0003-use-react-vite-web-client-stack.md) | Use React, TypeScript and Vite as the web client stack | frontend (web) | Accepted | 2026-11-30 |
| [0004](0004-use-github-projects-and-kanban-for-organisation.md) | Use GitHub Projects and Kanban to organise the project | organisation | Accepted | 2026-11-30 |
| [0005](0005-use-github-for-versioning.md) | Use GitHub, GitHub Flow and Conventional Commits for versioning | versioning | Accepted | 2026-12-01 |
| [0006](0006-use-react-native-expo-mobile-client-stack.md) | Use React Native, Expo and TypeScript as the mobile client stack | frontend (mobile) | Accepted | 2026-12-01 |
| [0007](0007-use-modular-monolith-with-workers-backend-architecture.md) | Use a modular monolith with workers as the back-end architecture | backend | Accepted | 2026-12-09 |
| [0008](0008-keep-models-central-and-queries-in-their-module.md) | Keep the database models central and the queries in their module | backend, persistence | Accepted | 2026-12-09 |
| [0009](0009-use-apscheduler-in-api-process-for-hooks.md) | Use APScheduler and worker threads inside the API process for hooks | backend | Proposed | 2026-12-12 |
| [0010](0010-dispatch-reactions-through-an-explicit-registry.md) | Dispatch REActions through an explicit registry | backend | Proposed | 2026-12-11 |
| [0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md) | Link the output of a node to the input of the next one with placeholders | backend | Proposed | 2026-12-12 |
| [0012](0012-save-a-workflow-with-its-action-and-reactions.md) | Save a workflow, its action and its REActions, in one request | backend | Superseded by [0015](0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md) | 2026-12-13 |
| [0013](0013-use-caddy-reverse-proxy-for-https.md) | Use a Caddy reverse proxy container for HTTPS | infrastructure | Proposed | 2026-12-13 |
| [0014](0014-stop-a-workflow-with-a-condition-node.md) | Stop a workflow with a condition node registered as a REAction | backend | Superseded by [0015](0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md) | 2026-12-14 |
| [0015](0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md) | Store a workflow as a tree of nodes linked by edges | backend, persistence, frontend | Proposed | 2026-12-21 |
| [0016](0016-add-an-ai-node-behind-a-provider-interface.md) | Add an AI node behind a provider interface | backend | Proposed | 2026-12-28 |
| [0017](0017-expose-the-ai-providers-and-models-through-an-ai-router.md) | Expose the AI providers and models through an `ai` router | backend | Proposed | 2026-12-28 |

## Statuses

- **Proposed**: under discussion.
- **Accepted**: in force. Never edited afterwards.
- **Deprecated**: no longer relevant, with no replacement.
- **Superseded**: replaced by a newer ADR, which is linked.
