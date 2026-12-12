# ADR-0012: Update a workflow by replacing its REActions in one request

- **Status:** Proposed
- **Date:** 2026-12-13
- **Deciders:** Leroy Antoine
- **Scope:** backend

## Context and problem

A user builds a workflow in the web or mobile client: a name and a chain of REActions. The server stores the chain in the `nodes` table, where each row has a `position` that is unique per workflow. The clients need a way to save it. The REActions of a workflow depend on each other (a node can use the output of the previous one), so the saved chain must always be consistent.

## Decision drivers

- A workflow is never left half-saved (3)
- A user can only change their own workflows (3)
- The server checks every REAction before saving it (3)
- Simple for the clients and for the team (2)

## Considered options

### Option 1: One route per node (add, change, delete, move)

- **Pros:** small requests.
- **Cons:** inserting a node in the middle shifts the `position` of the others, with several requests that can fail in between. The client must keep the order in step with the server.

### Option 2: One `PUT /workflows/{id}` that replaces all the REActions

- **Pros:** one transaction, so the workflow is saved whole or not at all. The order is the order of the list. Fits an editor that saves the whole graph.
- **Cons:** the client sends the whole list even for a small change.

### Option 3: Partial update (`PATCH`) with only what changed

- **Pros:** smaller requests.
- **Cons:** the server must merge lists, so deciding what "changed" means for an ordered list is hard.

## Decision

We choose **option 2**: `PUT /workflows/{id}` takes the name, an optional `enable` (kept when missing) and the full list of `reactions` (`type` + `params`), which replaces the old list. The rules:

- Every REAction is checked with the connectors registry (`validate_reaction`) before anything is written. An unknown key or invalid `params` gives `422` with the index of the REAction, and nothing changes. Placeholders (`{{previous.name}}`) are not filled at that point.
- The workflow must belong to the logged-in user: otherwise `404`, the same answer as for a workflow that does not exist.
- The nodes are deleted and recreated with positions `0..n-1`, in the same transaction as the other changes.
- The list is limited to 50 REActions.

The action (trigger) of the workflow is **not** part of this route. It lives in the `hooks` module, which already depends on `workflows`: the workflows module cannot call it without a circular import.

## Consequences

### Positive

- A workflow is always saved whole, and the chain keeps its order.
- Validation happens on save, so a broken workflow is refused instead of failing when it runs.

### Negative

- The ids of the nodes change at every update. Nothing else refers to them yet (no execution history by node).
- A placeholder that names a field the previous node does not produce is accepted: it gives an empty text at run time.
- A workflow cannot get its action through this route: another route is needed for it.

### Neutral

- Where the route to set the action lives (`hooks` module, with the ownership check done through the `workflows` module) is left to the next issue.

## Links

- Related: [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md), [ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md)
