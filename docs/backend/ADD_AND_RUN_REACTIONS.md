# Add and run REActions

One folder per third-party service. `registry.py` lists every REAction a workflow can run
(see [ADR-0010](../adr/0010-dispatch-reactions-through-an-explicit-registry.md)).

## Add a REAction

The example adds `discord.send_alert`. For a new service, first create its folder
`connectors/<service>/` with the same files.

### 1. The parameters, in `<service>/schemas.py`

A Pydantic model: this is the JSON saved for the node of the workflow.

```python
class DiscordAlert(BaseModel):
    title: str = Field(max_length=100)
```

### 2. The function, in `<service>/reactions.py`

```python
async def run_send_alert(
    params: DiscordAlert, user_id: int, previous_node: dict[str, Any] | None
) -> dict[str, Any]:
    await post_message(
        settings.discord_webhook_url, DiscordJson(content=f"Alert: {params.title}")
    )
    return {}
```

- Keep this signature, even if you do not use `user_id` or `previous_node`.
- `previous_node` can be `None`: read it with `(previous_node or {}).get("key")`.
- Return what the next node can use, or `{}`. The registry puts it on the `out` branch.
- A REAction that chooses where the workflow goes (like `logic.if`) declares its outputs with
  `branches=(...)` in its `Reaction(...)` entry and returns `NodeResult(output, branch)` to say
  which one it took (`true` or `false` for `logic.if`). Only the next nodes on that branch run.
  `NodeResult(output, None)` ends the path.
- If its outputs depend on its params (like the `else_if_<n>` of `logic.if`), also give
  `branches_for=`: a function from the validated params to the branches (ADR-0016).
- Use `httpx.AsyncClient` for outbound calls, never a blocking library.
- Raise your own error (such as `DiscordError`) when the service fails. Use `from None` if
  the original error contains a secret, and never log secrets or personal data.

### 3. Export it, in `<service>/__init__.py`

```python
from .reactions import run_send_alert as run_send_alert
from .schemas import DiscordAlert as DiscordAlert
```

### 4. Register it, in `registry.py`

```python
REACTIONS = {
    "discord.post_message": Reaction(...),
    "discord.send_alert": Reaction(
        service="discord",
        name="Send an alert",
        description="Post an alert with a title in a Discord channel.",
        model=DiscordAlert,
        run=run_send_alert,
    ),
}
```

`service`, `name` and `description` are what the user sees in the catalogue (`GET /reactions`).
The form is built from the JSON Schema of `model`: nothing else to list by hand.

### 5. Finish

- Add a test in `backend/tests/modules/connectors/`, with the outbound call mocked
  (see `test_registry.py`).
- Add the REAction to [`docs/SERVICES.md`](../SERVICES.md).
- A new setting goes in `app/core/config.py` and `.env.example`.
- From `backend/`: `uv run ruff check && uv run mypy app && uv run pytest`.

## Run a REAction (worker)

```python
result = asyncio.run(
    run_reaction("discord.post_message", {"content": "Hello"}, user_id=1)
)
result.output  # what the next nodes get as `previous_node`
result.branch  # the branch they hang from: "out", "true" for logic.if, None to stop there
```

`previous_node` is optional: pass the output of the parent node to link them.

### Placeholders in `params`

The user can write placeholders in the texts of the saved JSON. `run_reaction` replaces them
with the data of the run before checking the JSON, so a REAction never sees them
(`app/modules/connectors/link_previous_to_next.py`).

| Placeholder | Replaced by |
|---|---|
| `{{previous.subject}}` | the field `subject` of the parent node's output |
| `{{previous_node}}` | the parent node's whole output, one `name: value` line per field |
| `{{trigger.subject}}` | the field `subject` of the event that started the run (`trigger=`) |
| `{{nodes.<ref>.subject}}` | the field `subject` of the output of the node `<ref>` (`nodes=`) |

`{{nodes.<ref>.x}}` must name a node above this one in the tree (its parent, the parent of its
parent...): saving a workflow where it names a sibling, a node below or an unknown node is
refused with `422`. The runner passes `trigger` and `nodes` to `run_reaction`.

```python
run_reaction(
    "discord.post_message",
    {"content": "New mail from {{previous.sender}}: {{previous.subject}}"},
    user_id=1,
    previous_node={"subject": "Invoice", "sender": "paul@example.com"},
)  # sends "New mail from paul@example.com: Invoice"
```

Without that data, or for a field that does not exist, the placeholder becomes an empty
text. Placeholders are filled in dicts and lists too (such as `embeds`).

| Error | Cause |
|---|---|
| `ValueError` | unknown key or invalid parameters, nothing ran; or the REAction took a branch it does not declare |
| `DiscordError` | the call to Discord failed |

Also catch any other `Exception`: a failing REAction must not stop the worker thread.

To add an action (the trigger of a workflow), see [Add and run actions](ADD_AND_RUN_ACTIONS.md).
