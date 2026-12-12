"""Registry of the REActions a workflow can run.

The database stores a key and a JSON; the worker gives them to `run_reaction`.
Only what is listed in `REACTIONS` can be run.

Every REAction function has the same shape:

    async def run_x(params: XModel, user_id: int, previous_node: dict | None) -> dict
"""

from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel

from .discord import DiscordJson, run_post_message
from .link_previous_to_next import fill_params

ReactionFunction = Callable[
    [Any, int, dict[str, Any] | None], Awaitable[dict[str, Any]]
]

REACTIONS: dict[str, tuple[type[BaseModel], ReactionFunction]] = {
    "discord.post_message": (DiscordJson, run_post_message),
}


async def run_reaction(
    key: str,
    params: dict[str, Any],
    user_id: int,
    previous_node: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the REAction `key` and return what it publishes for the next node.

    - `params`: the JSON saved for this node of the workflow. Its placeholders
      (`{{previous.name}}`, `{{previous_node}}`) are replaced by the output of
      the previous node before the check, see `link_previous_to_next.py`.
    - `user_id`: owner of the workflow, to find their credentials.
    - `previous_node`: output of the previous node, or `None`.

    Raises `ValueError` if the key is unknown or if `params` are invalid
    (`pydantic.ValidationError` is a `ValueError`). Errors of the REAction
    itself, such as `DiscordError`, are not caught here.
    """
    if key not in REACTIONS:
        raise ValueError(f"unknown reaction: {key}")
    model, function = REACTIONS[key]
    filled = fill_params(params, previous_node)
    return await function(model.model_validate(filled), user_id, previous_node)
