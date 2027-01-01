# ADR-0016: Add an AI node behind a provider interface

- **Status:** Proposed
- **Date:** 2026-12-28
- **Deciders:** Leroy Antoine
- **Scope:** backend

## Context and problem

The project wants an "AI node": a REAction that sends a prompt to a language model and publishes the answer for the next nodes. Several vendors must be usable (Mistral, Groq, OpenAI, Claude...), and the user picks the vendor, then the model, in the settings of the node. Each vendor has its own URL, authentication, request body and answer shape. We need a design where adding a vendor does not touch the node, the registry or the workers.

## Decision drivers

- Adding a vendor is one new file and one line (3)
- The API key can move from the environment to an encrypted per-user table without changing the node (3)
- A bad provider is refused when the workflow is saved, not when it runs (2)
- No new dependency (2)
- A key never appears in an error message or a log (3)

## Considered options

### Option 1: One REAction per vendor (`mistral.generate`, `openai.generate`...)

- **Pros:** same pattern as `discord` and `telegram`, nothing new.
- **Cons:** the catalogue grows with every vendor and the front needs a new node type each time. The code to read the answer and to handle errors is copied for each vendor. It does not match the "one AI node with a drop-down list" the front wants.

### Option 2: One REAction `ai.generate_text`, vendors behind an `AIProvider` class

- **Pros:** one entry in the catalogue. `provider` and `model` are parameters of the node. A vendor is a subclass of `AIProvider` (`list_models`, `generate`) listed in `PROVIDERS`. The same class later gives the list of models to the front.
- **Cons:** the interface is a lowest common denominator: plain text in, plain text out. Vendor-specific features (tools, images) will need the interface to grow.

### Option 3: One SDK per vendor (`mistralai`, `openai`, `anthropic`...)

- **Pros:** less HTTP code to write.
- **Cons:** one dependency per vendor, each needing approval, with its own error types and its own way to leak a key into an exception. The project already calls its services with `httpx`.

## Decision

We choose **option 2**, with `httpx` and no SDK, because it gives one node for the front and keeps a new vendor to one file.

- `app/modules/connectors/ai/` has `providers/` (`base.py` with `AIProvider` and `AIError`, one file per vendor: `mistral.py`, `gemini.py`, `groq.py`, and `_http.py` for the error handling they share), `schemas.py` (`AIJson`: `provider`, `model`, `prompt`), `reactions.py` and `credentials.py`.
- A provider is stateless and receives the API key on each call. Where the key comes from is only decided by `credentials.get_api_key(user_id, provider)`, an async function that reads `MISTRAL_API_KEY`, `GEMINI_API_KEY` or `GROQ_API_KEY` for now.
- `AIJson` refuses an unknown `provider` when the workflow is saved. The model is not checked there (it needs a network call): an unknown model fails when the node runs.
- The node is registered as `ai.generate_text` in `REACTIONS` ([ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md)), so it is listed by `GET /reactions`. Its output is `{"text": "<answer>"}`, read by the next node with `{{previous.text}}` ([ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md)).
- Providers raise `AIError` with `from None`, with a fixed message built from the HTTP status: neither the key nor the prompt can leak.

## Consequences

### Positive

- Adding a vendor such as OpenAI is one class and one line in `PROVIDERS`.
- The front gets one node type and builds the form from `params_schema`.
- Moving the key to the database changes `credentials.py` only.

### Negative

- Only text in, text out. Giving the AI access to the other REActions (tools) will need to extend `AIProvider`, probably with a new ADR.
- Until the key table exists, every user shares the one key of the server: its quota is shared too.
- A model id is not checked when the workflow is saved.

### Neutral

- `httpx` is declared in the `dev` dependency group, while Discord, Telegram and this node use it at runtime. It works because Docker runs `uv sync --frozen` (dev group included), but it should be moved to the main dependencies before a production image that skips the dev group.

## Links

- Related: [ADR-0010](0010-dispatch-reactions-through-an-explicit-registry.md), [ADR-0011](0011-link-the-output-of-a-node-to-the-input-of-the-next.md), [ADR-0017](0017-expose-the-ai-providers-and-models-through-an-ai-router.md)
- Mistral API: <https://docs.mistral.ai/api/>
- Gemini API: <https://ai.google.dev/api>
- Groq API: <https://console.groq.com/docs/api-reference>
