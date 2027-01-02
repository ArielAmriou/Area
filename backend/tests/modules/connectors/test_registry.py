import asyncio
from unittest.mock import AsyncMock

import pytest

from app.modules.connectors import NodeResult, registry
from app.modules.connectors.discord import reactions


def test_known_key_calls_its_function(monkeypatch: pytest.MonkeyPatch) -> None:
    send = AsyncMock()
    monkeypatch.setattr(reactions, "post_message", send)

    result = asyncio.run(
        registry.run_reaction("discord.post_message", {"content": "hi"}, user_id=1)
    )

    assert result == NodeResult({}, "out")
    send.assert_awaited_once()
    assert send.await_args is not None
    assert send.await_args.args[1].content == "hi"


@pytest.mark.parametrize(
    ("key", "params"),
    [
        ("discord.unknown", {}),
        ("discord.post_message", {"content": "x" * 2001}),
    ],
)
def test_bad_key_or_params_runs_nothing(
    monkeypatch: pytest.MonkeyPatch, key: str, params: dict[str, str]
) -> None:
    send = AsyncMock()
    monkeypatch.setattr(reactions, "post_message", send)

    with pytest.raises(ValueError):
        asyncio.run(registry.run_reaction(key, params, user_id=1))

    send.assert_not_awaited()


def test_timer_check_always_triggers_and_keeps_the_state() -> None:
    state = {"kept": 1}
    events, new_state = asyncio.run(
        registry.check_action(
            "timer.every", {"type": "minutes", "minutes": 5}, user_id=1, state=state
        )
    )

    assert len(events) == 1
    assert "fired_at" in events[0]
    assert new_state == state


@pytest.mark.parametrize(
    ("key", "params"),
    [("timer.unknown", {}), ("timer.every", {"type": "minutes", "minutes": 0})],
)
def test_check_rejects_bad_key_or_params(key: str, params: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        asyncio.run(registry.check_action(key, params, user_id=1, state={}))


def test_a_plain_output_is_put_on_the_out_branch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reactions, "post_message", AsyncMock())

    result = asyncio.run(
        registry.run_reaction("discord.post_message", {"content": "hi"}, user_id=1)
    )

    assert result.branch == "out"


def test_an_undeclared_branch_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    async def wrong_branch(*args: object) -> NodeResult:
        return NodeResult({}, "maybe")

    entry = registry.REACTIONS["logic.if"]
    monkeypatch.setitem(
        registry.REACTIONS,
        "logic.if",
        registry.Reaction(
            service=entry.service,
            name=entry.name,
            description=entry.description,
            model=entry.model,
            run=wrong_branch,
            branches=entry.branches,
        ),
    )

    with pytest.raises(ValueError, match="undeclared branch"):
        asyncio.run(
            registry.run_reaction(
                "logic.if", {"left": "a", "operator": "equals", "right": "a"}, 1
            )
        )
