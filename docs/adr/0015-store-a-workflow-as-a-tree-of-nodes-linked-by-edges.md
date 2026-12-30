# ADR-0015: Store a workflow as a tree of nodes linked by edges

- **Status:** Proposed
- **Date:** 2026-12-21
- **Deciders:** pierrick
- **Scope:** backend, persistence, frontend

## Context and problem

A workflow is a straight list of REActions: the `nodes` table has a `position` that is unique per workflow ([ADR-0012](0012-save-a-workflow-with-its-action-and-reactions.md)), each node reads only the output of the node before it ([ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md)), and a false condition can only stop the whole run ([ADR-0014](0014-stop-a-workflow-with-a-condition-node.md)). Users need more: an "else" path, several REActions after the same step, and routing on a value (for example the category of an email). ADR-0014 already listed "real branches with a graph of nodes" as the next step.

## Decision drivers

- A workflow can branch (if / else, one path per value) and fan out (several next steps) (3)
- The database keeps the graph consistent, not only the Python code (3)
- `{{previous.x}}` keeps one clear meaning (3)
- A workflow is still saved whole or not at all (3)
- Merge nodes (several parents) can be added later without a new data model (2)
- Small enough to build and review step by step (2)

## Considered options

### Option 1: Keep the list and add `parent_id` + `branch` columns to `nodes`

- **Pros:** one table, small migration.
- **Cons:** a node can only ever have one parent: merge nodes would need a new model. The trigger has no row in `nodes`, so its children need a special value.

### Option 2: The whole graph in one JSONB column of `workflows`

- **Pros:** simplest to save and load, matches the shape the clients send.
- **Cons:** the database checks nothing (dangling edges, duplicate ids). Every rule lives in Python. Node ids cannot be referenced later by a per-node run history.

### Option 3: A `nodes` table and an `edges` table, restricted to a tree for now

- **Pros:** foreign keys and constraints keep the graph consistent. A unique constraint on the target of an edge makes it a tree; dropping it later allows merge nodes with no other change. Each node keeps its row, ready for a per-node run history.
- **Cons:** two tables to write in one save, and the client ids must be mapped to database ids.

### Option 4: Do nothing

- **Pros:** nothing to build.
- **Cons:** no "else", no parallel steps, no routing.

## Decision

We choose **option 3**, because the database keeps the graph consistent and the model already allows merge nodes, while the tree keeps the runner and `{{previous.x}}` simple.

### Data

- `nodes` gets a `ref` column: a stable id chosen by the client (`"n1"`, a UUID), unique per workflow. `position` and its unique constraint are dropped.
- A new `edges` table: `workflow_id`, `source_node_id`, `target_node_id`, `branch`.
  - `source_node_id` is `NULL` for an edge that starts at the trigger (the trigger lives in `hooks`, not in `nodes`).
  - `branch` is the output of the source node the edge leaves from: `out` for most nodes, `true` for `logic.if`.
  - Both node ids are foreign keys with `ON DELETE CASCADE`.
  - `UNIQUE(target_node_id)`: a node has at most one parent, so the graph is a tree.
- The migration turns every existing list into a chain: trigger → position 0 → position 1 → …
- The tables belong to the `workflows` module ([ADR-0008](0008-keep-models-central-and-queries-in-their-module.md)).

### Outputs

- Every REAction declares its **branches** in the registry ([ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md)), sent to the clients by `GET /reactions`. Default: `("out",)`. `logic.if`: `("true",)`.
- A REAction picks the branch it leaves from on each run, or none to end the path. Only the children on that branch run.
- Any number of edges can leave the same branch: all their targets run.

### Save

- `PUT /workflows/{id}` keeps replacing the whole workflow in one transaction (ADR-0012), with `nodes` (`id`, `type`, `params`) and `edges` (`source`, `target`, `branch`) instead of `reactions`. `source: "trigger"` is the trigger.
- Before anything is written, the server checks: unique node ids, edges between existing nodes, a branch the source node declares, one parent per node, no cycle, every node reachable from the trigger, at most 50 nodes. An error gives `422` with the index of the node or the edge.
- `PATCH /workflows/{id}` changes only the name or the switch, so the clients no longer send the graph back to turn a workflow on or off.

### Run

- The runner starts from the children of the trigger and walks the tree. Each node gets the output of its parent as `previous_node`.
- Sibling branches run in parallel. A failing node stops its own subtree only.
- `logic.if` no longer raises `StopWorkflow`: it leaves from `true`, or ends the path when false, so "continue only if" works as before. An "else" (`false` branch) is left for later: it only needs the branch declared on `logic.if`, with no change to the data model or the runner. *Update:* done, `logic.if` now has `("true", "false")`, and else-if branches in between ([ADR-0016](0016-let-a-condition-have-else-if-branches.md)).

### Data between nodes

- `{{previous.x}}` and `{{previous_node}}` keep their meaning: the output of the parent (ADR-0011).
- New: `{{trigger.x}}` for the event of the trigger, and `{{nodes.<ref>.x}}` for any ancestor. A reference to a node that is not an ancestor is refused on save.

## Consequences

### Positive

- If / else, routing and parallel steps in one workflow.
- The database refuses a broken graph even if the Python checks miss it.
- Merge nodes later only need the unique constraint dropped and a rule for when a node with several parents runs.
- A node keeps a stable `ref` across saves.

### Negative

- The save format changes: both clients must move from `reactions` to `nodes` + `edges` at the same time as the server.
- The web builder must lay out a tree instead of a column, and the mobile client must show one.
- Parallel branches make the order of side effects between siblings undefined.
- Node database ids still change at every save (delete and recreate); only `ref` is stable.

### Neutral

- No merge nodes yet: the tree is enough for the current use cases.
- Per-node run history (`success` / `failed` / `skipped`) is still to do; it can reference `nodes.id` or `ref`.

## Links

- Supersedes: [ADR-0012](0012-save-a-workflow-with-its-action-and-reactions.md) (save format), [ADR-0014](0014-stop-a-workflow-with-a-condition-node.md) (condition stops the run)
- Extends: [ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md) (placeholders)
- Related: [ADR-0008](0008-keep-models-central-and-queries-in-their-module.md), [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md)
