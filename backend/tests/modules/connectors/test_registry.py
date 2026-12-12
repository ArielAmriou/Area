import asyncio
from unittest.mock import AsyncMock

import pytest

from app.modules.connectors import registry
from app.modules.connectors.discord import reactions


def test_known_key_calls_its_function(monkeypatch: pytest.MonkeyPatch) -> None:
    send = AsyncMock()
    monkeypatch.setattr(reactions, "post_message", send)

    result = asyncio.run(
        registry.run_reaction("discord.post_message", {"content": "hi"}, user_id=1)
    )

    assert result == {}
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
