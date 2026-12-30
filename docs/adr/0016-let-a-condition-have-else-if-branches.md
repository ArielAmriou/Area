# ADR-0016: Let a condition have else-if branches

- **Status:** Proposed
- **Date:** 2026-12-30
- **Deciders:** pierrick
- **Scope:** backend, frontend

## Context and problem

`logic.if` has two branches, `true` and `false` ([ADR-0015](0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md)). Users also want "else if": test a second condition when the first is false, then a third, and so on, each with its own next steps. ADR-0015 fixes the branches of a node by its type, in the registry, so the number of branches of a node cannot follow what the user wrote.

## Decision drivers

- As many "else if" as the user needs, on the same step (1)
- Workflows saved before keep working, with no migration (2)
- Small change to the graph checks and the runner (3)
- The builder shows the branches before the workflow is saved (4)

## Considered options

### Option 1: Chain `logic.if` nodes on the `false` branch

- **Pros:** no change at all: the tree already allows it (2, 3).
- **Cons:** one step per condition: a long chain of steps for a simple choice, and the builder must guess which ones read as one "if / else if / else" (1).

### Option 2: A list of `else_ifs` in the params of `logic.if`, with branches computed from the params

- `logic.if` keeps `left`, `operator`, `right` (the `if`) and gets `else_ifs`: a list of conditions with the same fields, at most 50 (the node limit), empty by default.
- Its branches are `true`, then `else_if_1`, `else_if_2`... one per item, then `false`. The first true condition gives the branch; the next ones are not tested.
- A `Reaction` can declare `branches_for(params)`. The graph check and the runner ask the branches of a node from its type and its params.
- **Pros:** one step for the whole choice (1). Old params have no `else_ifs`, so they still have `true` and `false` (2). The data model and the runner loop do not change (3).
- **Cons:** the catalogue (`GET /reactions`) can only give the branches of the default params, `["true", "false"]`: the builder computes the `else_if_<n>` from the params itself (4). Removing an "else if" renumbers the ones after it: the builder must move their steps too.

### Option 3: A separate `logic.switch` node with one branch per value

- **Pros:** fits routing on a value (the category of an email).
- **Cons:** another node to learn, and it does not cover conditions with different operators (1).

## Decision

We choose **Option 2**, because it gives any number of "else if" on one step, keeps old workflows valid with no migration, and only adds one optional field to the registry.

## Consequences

### Positive

- "If / else if / else" is one step in the builder and in the run history.
- Other REActions can have branches that depend on their params with `branches_for`.

### Negative

- The rule `else_if_<n>` is written twice: in the server (`if_branches`) and in the web builder (`condition.ts`). A change to it must change both.
- Branches are named by position: removing an "else if" renumbers the next ones, and the history of past runs keeps the old numbers.

### Neutral

- A branch with no step still ends the path, so an `if` with nothing on `false` still works as "continue only if".
- `logic.switch` (Option 3) stays possible later for routing on a value.

## Links

- Related: [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md), [ADR-0015](0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md)
