"""Registry of the actions and REActions a workflow can run.

The database stores a key and a JSON. The scheduler and the worker give them to
`check_action` and `next_run_at` (actions) or `run_reaction` (REActions). Only
what is listed in `ACTIONS` and `REACTIONS` can be run.

An action has two functions:

    async def check_x(params: XModel, user_id: int, state: dict)
        -> tuple[list[dict], dict]
    def next_x(params: XModel, after: datetime, created_at: datetime | None)
        -> datetime | None

- `check` returns the new events (empty list: nothing triggered; each event
  runs the workflow once) and the new state of the hook (for example the last
  item seen, so the same event is never returned twice).
- `next_run` returns when to check again, or `None` to never run again.

Every REAction function has the same shape:

    async def run_x(params: XModel, user_id: int, previous_node: dict | None) -> dict

It returns its output, a `dict`, or a `NodeResult` (output + branch) when it
chooses its branch. A REAction declares its `branches`: the outputs the next
nodes can hang from (ADR-0015). Most have one, `out`. Those of `logic.if`
depend on its params: `true`, one `else_if_<n>` per `else if`, then `false`
(ADR-0016).
"""

import datetime as dt
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from app.models.edge import DEFAULT_BRANCH

from .discord import DiscordJson, run_post_message
from .link_previous_to_next import fill_params
from .logic import IfJson, if_branches, run_if
from .result import NodeResult
from .telegram import TelegramJson, run_send_message
from .timer import EveryJson, OnceJson, check_timer, next_every, next_once

ActionCheck = Callable[
    [Any, int, dict[str, Any]],
    Awaitable[tuple[list[dict[str, Any]], dict[str, Any]]],
]
ActionNextRun = Callable[[Any, dt.datetime, dt.datetime | None], dt.datetime | None]


@dataclass(frozen=True, kw_only=True)
class Action:
    """An action the user can pick as the trigger of a workflow.

    `service`, `name` and `description` are shown to the user in the catalogue
    (`GET /actions`, see `router.py`).
    """

    service: str
    name: str
    description: str
    model: type[BaseModel]
    check: ActionCheck
    next_run: ActionNextRun


ACTIONS: dict[str, Action] = {
    "timer.every": Action(
        service="timer",
        name="Every",
        description="Run the workflow regularly: every N minutes, day, week or month.",
        model=EveryJson,
        check=check_timer,
        next_run=next_every,
    ),
    "timer.once": Action(
        service="timer",
        name="Once",
        description="Run the workflow once, at a given date or after a delay.",
        model=OnceJson,
        check=check_timer,
        next_run=next_once,
    ),
}


def _get_action(key: str, params: dict[str, Any]) -> tuple[Action, BaseModel]:
    """The action `key` and its validated parameters, or `ValueError`."""
    if key not in ACTIONS:
        raise ValueError(f"unknown action: {key}")
    action = ACTIONS[key]
    return action, action.model.model_validate(params)


async def check_action(
    key: str, params: dict[str, Any], user_id: int, state: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Check the action `key`: return its new events and the new hook state.

    - `params`: the JSON saved for the hook.
    - `user_id`: owner of the workflow, to find their credentials.
    - `state`: what the previous check returned (`{}` the first time).

    Raises `ValueError` if the key is unknown or if `params` are invalid.
    Errors of the action itself (service down...) are not caught here: keep the
    old state then, so no event is lost.
    """
    action, validated = _get_action(key, params)
    return await action.check(validated, user_id, state)


def next_run_at(
    key: str,
    params: dict[str, Any],
    after: dt.datetime,
    created_at: dt.datetime | None = None,
) -> dt.datetime | None:
    """Next run (UTC) of the action `key`, or `None` if it will never run again.

    - `params`: the JSON saved for the hook.
    - `after`: the moment from which to look (usually now, or the last run).
    - `created_at`: when the hook was created. Only `timer.once` with
      `"type": "in"` needs it.

    Raises `ValueError` if the key is unknown, if `params` are invalid
    (`pydantic.ValidationError` is a `ValueError`) or if a datetime is naive.
    """
    if after.tzinfo is None:
        raise ValueError("`after` must be timezone-aware")
    action, validated = _get_action(key, params)
    return action.next_run(validated, after.astimezone(dt.UTC), created_at)


ReactionFunction = Callable[
    [Any, int, dict[str, Any] | None], Awaitable[dict[str, Any] | NodeResult]
]


@dataclass(frozen=True, kw_only=True)
class Reaction:
    """A REAction the user can add to a workflow.

    `service`, `name` and `description` are shown to the user in the catalogue
    (`GET /reactions`, see `router.py`).
    """

    service: str
    name: str
    description: str
    model: type[BaseModel]
    run: ReactionFunction
    branches: tuple[str, ...] = (DEFAULT_BRANCH,)
    """The outputs the next nodes can hang from, the same for every node of
    this type. Shown in the catalogue."""
    branches_for: Callable[[Any], tuple[str, ...]] | None = None
    """For a REAction whose branches depend on its params (`logic.if`): the
    branches of a node, from its validated params. `branches` then gives
    those of the default params."""

    def branches_of(self, params: BaseModel) -> tuple[str, ...]:
        """The branches of a node of this type with these validated params."""
        return self.branches_for(params) if self.branches_for else self.branches


REACTIONS: dict[str, Reaction] = {
    "discord.post_message": Reaction(
        service="discord",
        name="Post a message",
        description="Send a message to a Discord channel through a webhook.",
        model=DiscordJson,
        run=run_post_message,
    ),
    "telegram.send_message": Reaction(
        service="telegram",
        name="Send a message",
        description="Send a text message to a Telegram chat with the AREA bot.",
        model=TelegramJson,
        run=run_send_message,
    ),
    "logic.if": Reaction(
        service="logic",
        name="If / else",
        description=(
            "Compare two values. The steps under 'true' run if the condition is "
            "true. Otherwise each 'else if' is tested in order, and the steps "
            "under the first true one run. If none is true, the steps under "
            "'false' run."
        ),
        model=IfJson,
        run=run_if,
        branches=("true", "false"),
        branches_for=if_branches,
    ),
}


def validate_reaction(key: str, params: dict[str, Any]) -> None:
    """Check that `key` is a known REAction and that `params` fit its model.

    Nothing is run. The placeholders (`{{previous.name}}`) are not filled: they
    only get their value when the REAction runs.

    Raises `ValueError` if the key is unknown or if `params` are invalid
    (`pydantic.ValidationError` is a `ValueError`).
    """
    if key not in REACTIONS:
        raise ValueError(f"unknown reaction: {key}")
    REACTIONS[key].model.model_validate(params)


def reaction_branches(key: str, params: dict[str, Any]) -> tuple[str, ...]:
    """The branches of a node of the REAction `key` with these params.

    Raises `ValueError` if the key is unknown or if `params` are invalid.
    """
    if key not in REACTIONS:
        raise ValueError(f"unknown reaction: {key}")
    reaction = REACTIONS[key]
    return reaction.branches_of(reaction.model.model_validate(params))


async def run_reaction(
    key: str,
    params: dict[str, Any],
    user_id: int,
    previous_node: dict[str, Any] | None = None,
    *,
    trigger: dict[str, Any] | None = None,
    nodes: Mapping[str, dict[str, Any]] | None = None,
) -> NodeResult:
    """Run the REAction `key`: its output for the next nodes, and their branch.

    A branch of `None` ends the path: no next node runs.

    - `params`: the JSON saved for this node of the workflow. Its placeholders
      (`{{previous.name}}`, `{{trigger.name}}`, `{{nodes.<ref>.name}}`...) are
      filled before the check, see `link_previous_to_next.py`.
    - `user_id`: owner of the workflow, to find their credentials.
    - `previous_node`: output of the parent node, or `None`.
    - `trigger`: the event that started the run, or `None`.
    - `nodes`: the outputs of the nodes before this one in the tree, by ref.

    Raises `ValueError` if the key is unknown, if `params` are invalid
    (`pydantic.ValidationError` is a `ValueError`) or if the REAction took a
    branch it does not declare. Errors of the REAction itself, such as
    `DiscordError`, are not caught here.
    """
    if key not in REACTIONS:
        raise ValueError(f"unknown reaction: {key}")
    reaction = REACTIONS[key]
    filled = fill_params(params, previous_node, trigger=trigger, nodes=nodes)
    validated = reaction.model.model_validate(filled)
    result = await reaction.run(validated, user_id, previous_node)
    if not isinstance(result, NodeResult):
        result = NodeResult(result)
    if result.branch is not None and result.branch not in reaction.branches_of(
        validated
    ):
        raise ValueError(f"{key} took an undeclared branch: {result.branch}")
    return result
