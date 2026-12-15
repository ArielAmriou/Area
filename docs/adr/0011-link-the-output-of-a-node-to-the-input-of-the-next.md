# ADR-0011: Link the output of a node to the input of the next one with placeholders

- **Status:** Proposed
- **Date:** 2026-12-12
- **Deciders:** Leroy Antoine
- **Scope:** backend

## Context and problem

In a workflow, a node often needs data produced by the previous one: a REAction that posts a Discord message about the mail the Action just received. The user must be able to choose where that data goes, without writing code. The workers run the nodes one after the other, so something has to decide where the output of one node becomes the input of the next, without every REAction having to know about it. See [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md) for the registry.

## Decision drivers

- The REActions stay unaware of the other nodes (3)
- The user chooses where each value goes (3)
- One place to maintain, not one per REAction (2)
- Easy to read for a team new to FastAPI (2)

## Considered options

### Option 1: Each REAction reads `previous_node` itself

- **Pros:** nothing to build.
- **Cons:** every REAction must decide how to use the data, and the user cannot choose.

### Option 2: Merge the previous output into the `params` (`{**previous, **params}`)

- **Pros:** one line, nothing to configure.
- **Cons:** field names must match between two nodes. Everything the previous node produces is sent on, even what the user did not choose.

### Option 3: Placeholders in the texts of `params`, filled by `run_reaction`

- **Pros:** the user writes `{{previous.subject}}` or `{{previous_node}}` where they want the value. One function (`app/modules/connectors/link_previous_to_next.py`) serves all REActions. A REAction receives `params` that are already filled.
- **Cons:** a mistyped placeholder is not recognised and stays in the text. Only texts are filled.

## Decision

We choose **option 3**, because it is the only one where the user chooses the destination and the REActions need no change.

- The worker keeps the output of each node and passes it as `previous_node` to the next `run_reaction`.
- `run_reaction` fills the placeholders, validates the JSON, then calls the REAction, which returns the `dict` that becomes the next `previous_node`.
- `{{previous.name}}` is the value of one field. `{{previous_node}}` is the whole output, one `name: value` line per field.
- Without a previous node, or for a missing field, the placeholder becomes an empty text.
- A value inserted by a placeholder is not scanned again, so an output cannot trigger another placeholder.

## Consequences

### Positive

- A new REAction supports placeholders with no extra code.
- The worker only loops and passes the previous output.

### Negative

- Lists and sub-dictionaries inside an output are written as Python writes them.
- Placeholders are only filled in texts: a number field cannot take a value from the previous node.

### Neutral

- **Not decided here:** what the Action produces, so what the first REAction receives as `previous_node`. For the timer it is `None`. For a service such as mail, the hook check has to return a `dict`, and the in-memory queue entry (`HookCheck`) holds only ids today.
- Missing fields give an empty text, not an error. This may hide a typo in the name of a field.

## Links

- How to use it: [Add and run REActions](../backend/ADD_AND_RUN_REACTIONS.md)
- Related: [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md)
