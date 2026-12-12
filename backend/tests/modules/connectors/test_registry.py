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
