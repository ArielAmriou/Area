# ADR-0000: Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** AREA team
- **Scope:** organisation

## Context and problem

The AREA project picks its technologies through time-boxed spikes (`spikes/<layer>/DECISION.md`). Those documents are long: they hold the POC objectives, the scoring grid, the log and the dead ends. Six months from now, a newcomer (or an evaluator) asking "why FastAPI?" should not have to read a 200-line spike to find the answer, and the spike folders are meant to be archived once the decision is made.

## Decision drivers

- One short, stable place per decision, versioned with the code.
- Readable by someone who was not in the room.
- Reviewed through the same pull requests as the code.

## Considered options

### Option 1: Architecture Decision Records (ADR) in `docs/adr/`

- **Pros:** one decision per file, short, immutable, lives in the repository.
- **Cons:** one more document to write per decision.

### Option 2: Keep only the spike `DECISION.md` files

- **Pros:** no extra work.
- **Cons:** several decisions per file, mixed with working notes; the spike folders are temporary.

### Option 3: Do nothing (decisions in chat, Notion or GitHub issues)

- **Pros:** no writing.
- **Cons:** the reasons are lost; nothing to show the evaluator.

## Decision

We record every significant architecture decision as an ADR in `docs/adr/`, using the MADR format described in [template.md](template.md).

Rules:

1. **One decision per file**, named `NNNN-title-in-kebab-case.md`, numbered sequentially with four digits.
2. **An accepted ADR is never edited** (typos excepted). If the context changes, write a new ADR that supersedes the old one, and set the old one to `Superseded by ADR-NNNN`.
3. Statuses: `Proposed`, `Accepted`, `Deprecated`, `Superseded`.
4. 1 to 2 pages. The detailed evidence stays in the spike, and the ADR links to it.
5. Write an ADR when a choice is costly to change, affects the whole team, will last, or had several serious alternatives.
6. Add every new ADR to the index in [README.md](README.md).

## Consequences

### Positive

- The "why" of each technology is findable in one minute.
- The spike folders can be archived without losing the decisions.

### Negative

- Each decision costs a short extra write-up, and the index must be kept up to date by hand.

### Neutral

- The spikes remain the source of the evidence; ADRs summarise and link to them.

## Links

- Michael Nygard, *Documenting Architecture Decisions* (2011)
- MADR: <https://adr.github.io/madr/>
- Guide followed: <https://www.stephane-robert.info/docs/documenter/concevoir/adr/>
