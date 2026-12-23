# ADR-0014: Stop a workflow with a condition node registered as a REAction

- **Status:** Superseded by [ADR-0015](0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md)
- **Date:** 2026-12-14
- **Deciders:** pierrick
- **Scope:** backend

## Context and problem

Users need to run the rest of a workflow only in some cases: post on Discord only if the mail subject contains "invoice". A workflow is a straight list of nodes, stored with a unique `position` ([ADR-0012](0012-save-a-workflow-with-its-action-and-reactions.md)), and each node only reads the output of the node just before it ([ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md)). The condition has to fit in that model, or the model has to change.

## Decision drivers

- No change to the database, the save route or the clients' data format (3)
- A false condition is not reported as a failure (2)
- The nodes after the condition can still read the data from before it (3)
- Small enough to build and review now (2)

## Considered options

### Option 1: A `logic.if` node in the REAction registry that stops the chain

- **Pros:** reuses the registry (validation on save, catalogue, form from the JSON Schema) and the placeholders. No migration, no new route.
- **Cons:** no "else" branch: a false condition only stops the workflow.

### Option 2: Real branches (if / else) with a graph of nodes

- **Pros:** two paths in one workflow.
- **Cons:** needs an edges table or `parent_id` + `branch` columns, a new save format replacing ADR-0012, a runner that walks a tree, and a builder that draws a tree. Much bigger.

### Option 3: Do nothing

- **Pros:** nothing to build.
- **Cons:** every event runs every node.

## Decision

We choose **option 1**, because it fits the current list model with no migration and covers the common need, "continue only if".

- Key `logic.if`, parameters `left`, `operator`, `right` (`app/modules/connectors/logic/`). `left` and `right` take placeholders, filled by `run_reaction` like any REAction.
- Operators: `equals`, `not_equals`, `contains`, `not_contains` compare texts, case-sensitive. `greater_than` and `less_than` compare numbers; `is_odd` and `is_even` test `left` alone as a whole number, and `right` is optional. A value that is not a number raises `ValueError`, which is a failure.
- True: the node returns the previous output unchanged, so the next node still reads the data from before the condition.
- False: the node raises `StopWorkflow`. The runner (`workflows/service.py`) stops the chain and does not treat it as an error.

## Consequences

### Positive

- One more file in `connectors/` and one `except` in the runner. Web and mobile get the node from `GET /reactions` with no change.
- Several conditions in a row behave as "and".

### Negative

- No "else" and no "or": a false condition can only stop the workflow.
- `logic` is listed as a service in `GET /about.json`, like `timer`, though it calls no third-party service.
- Comparisons only see texts, since placeholders only fill texts (ADR-0011).

### Neutral

- A stopped run and a failed run both end the chain today. They will differ once the execution history is saved ("skipped" or "failed").
- If an "else" is needed later, option 2 can reuse the same comparison (`is_true`).

## Links

- Related: [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md), [ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md), [ADR-0012](0012-save-a-workflow-with-its-action-and-reactions.md)
