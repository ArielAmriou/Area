# Add and run actions

An action is the trigger of a workflow: "a new PR was opened", "it is 08:00". One folder per
third-party service. `registry.py` lists every action a workflow can use, next to the
REActions (see [ADR-0010](../adr/0010-dispatch-reactions-through-an-explicit-registry.md)).

An action is checked by polling: the scheduler picks the hooks that are due, the worker
**checks** each one, and the hook gets its **next run**. So every action has two functions:

| Function | Answers | Timer | Polling action (new GitHub PR) |
|---|---|---|---|
| `check` | "Did something happen?" | always yes | calls the GitHub API |
| `next_run` | "When do I check again?" | depends on the `type` of the JSON | 1 minute later |

## Add an action

The example adds `github.new_pull_request`. For a new service, first create its folder
`connectors/<service>/` with the same files (see `connectors/timer/` for a complete one).

### 1. The parameters, in `<service>/schemas.py`

A Pydantic model: this is the JSON saved for the hook.

```python
class NewPullRequestJson(BaseModel):
    repository: str = Field(pattern=r"^[\w.-]+/[\w.-]+$")  # "owner/repo"
```

When one action has several variants, use a `type` field and a discriminated union, like
`EveryJson` in `timer/schemas.py`.

### 2. The check, in `<service>/actions.py`

```python
async def check_new_pull_request(
    params: NewPullRequestJson, user_id: int, state: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    pulls = await list_pull_requests(params.repository, user_id)  # newest first
    last_seen = state.get("last_id")
    if last_seen is None:  # first check: remember where we are, trigger nothing
        return [], {"last_id": pulls[0]["id"] if pulls else 0}
    new = [p for p in pulls if p["id"] > last_seen]
    events = [{"title": p["title"], "url": p["html_url"]} for p in new]
    return events, {"last_id": max((p["id"] for p in new), default=last_seen)}
```

- Keep this signature, even if you do not use `user_id` or `state`.
- **Events:** return a list. Empty means nothing happened. Each event runs the workflow
  once, and its dict is what the next node receives (`previous_node` of the REAction).
- **State:** what you return is given back at the next check (`{}` the first time). Keep
  there what you need to never return the same event twice, such as the last id seen.
- Use `httpx.AsyncClient` for outbound calls, never a blocking library.
- Raise your own error when the service fails, with `from None` if the original error
  contains a secret. Do not return an empty list instead: the worker must keep the old
  state, so nothing is lost.

### 3. The next run, in `<service>/actions.py`

```python
def next_new_pull_request(
    params: NewPullRequestJson, after: datetime, created_at: datetime | None
) -> datetime | None:
    return after + timedelta(minutes=1)
```

- `after` is already in UTC. Return a time strictly after it.
- Return `None` when the action will never run again (like `timer.once`): the hook's
  `next_run_at` is then set to NULL, so it is never due again.
- `created_at` is when the hook was created. Most actions ignore it.

### 4. Export them, in `<service>/__init__.py`

```python
from .actions import check_new_pull_request as check_new_pull_request
from .actions import next_new_pull_request as next_new_pull_request
from .schemas import NewPullRequestJson as NewPullRequestJson
```

### 5. Register it, in `registry.py`

```python
ACTIONS = {
    "timer.every": Action(...),
    "github.new_pull_request": Action(
        service="github",
        name="New pull request",
        description="Run the workflow when a pull request is opened.",
        model=NewPullRequestJson,
        check=check_new_pull_request,
        next_run=next_new_pull_request,
    ),
}
```

`service`, `name` and `description` are what the user sees in the catalogue (`GET /actions`).
The form is built from the JSON Schema of `model`: nothing else to list by hand.

### 6. Finish

- Add tests in `backend/tests/modules/connectors/`, with the outbound call mocked: a first
  check, a check with new events, a check with nothing new.
- Add the action to [`docs/SERVICES.md`](../SERVICES.md).
- A new setting goes in `app/core/config.py` and `.env.example`.
- From `backend/`: `uv run ruff check && uv run mypy app && uv run pytest`.

## Run an action

The worker checks the action and saves the new state:

```python
events, state = asyncio.run(
    check_action("github.new_pull_request", hook_params, user_id=1, state=hook_state)
)
```

Then the worker computes the next run (both calls are in `run_hook_check()`, `app/modules/hooks/service.py`):

```python
run = next_run_at("timer.every", {"type": "minutes", "minutes": 5}, now)
```

| Error | Cause |
|---|---|
| `ValueError` | unknown key, invalid parameters, or a naive datetime (`next_run_at`); nothing ran |
| Your service error | the call to the service failed: keep the old state |

Also catch any other `Exception`: a failing action must not stop the worker thread.

Each row of the `hooks` table (`app/models/hook.py`) holds what these calls need:

| Column | Passed as |
|---|---|
| `type` | the action key, such as `timer.every` |
| `params` | `params` (JSON) |
| `state` | `state` of `check_action`; save the state it returns (`{}` before the first check) |
| `next_run_at` | save what `next_run_at` returns; `None` is saved as NULL (never due again, `enable` unchanged) |
| `created_at` | `created_at` of `next_run_at` |
