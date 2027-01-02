import asyncio
import functools
import json
from unittest.mock import AsyncMock

import httpx
import pytest

from app.modules.connectors import NodeResult, registry
from app.modules.connectors.telegram import (
    TelegramError,
    TelegramJson,
    reactions,
)

TOKEN = "123456:SECRET-TOKEN"
MESSAGE = TelegramJson(chat_id="42", text="hello")


def _mock_telegram(
    monkeypatch: pytest.MonkeyPatch, handler: httpx.MockTransport
) -> None:
    """Make `send_message` talk to `handler` instead of the network."""
    monkeypatch.setattr(
        reactions.httpx,
        "AsyncClient",
        functools.partial(httpx.AsyncClient, transport=handler),
    )


def test_sends_the_message_and_returns_its_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 7}})

    _mock_telegram(monkeypatch, httpx.MockTransport(handler))

    message_id = asyncio.run(reactions.send_message(TOKEN, MESSAGE))

    assert message_id == 7
    assert str(seen[0].url) == f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    assert json.loads(seen[0].content) == {"chat_id": "42", "text": "hello"}


def test_refused_message_raises_without_the_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"ok": False, "description": "chat not found"})

    _mock_telegram(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(TelegramError) as error:
        asyncio.run(reactions.send_message(TOKEN, MESSAGE))

    assert "400" in str(error.value)
    assert TOKEN not in str(error.value)
    assert error.value.__cause__ is None
    assert error.value.__suppress_context__


def test_network_failure_raises_without_the_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    _mock_telegram(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(TelegramError) as error:
        asyncio.run(reactions.send_message(TOKEN, MESSAGE))

    assert TOKEN not in str(error.value)


def test_unexpected_answer_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_telegram(
        monkeypatch, httpx.MockTransport(lambda r: httpx.Response(200, json={}))
    )

    with pytest.raises(TelegramError, match="unexpected"):
        asyncio.run(reactions.send_message(TOKEN, MESSAGE))


def test_missing_token_raises_before_any_call() -> None:
    with pytest.raises(TelegramError, match="not set"):
        asyncio.run(reactions.send_message("", MESSAGE))


def test_registry_runs_it_and_publishes_the_message_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    send = AsyncMock(return_value=9)
    monkeypatch.setattr(reactions, "send_message", send)

    result = asyncio.run(
        registry.run_reaction(
            "telegram.send_message",
            {"chat_id": "42", "text": "New PR: {{previous.title}}"},
            user_id=1,
            previous_node={"title": "Fix bug"},
        )
    )

    assert result == NodeResult({"message_id": 9})
    assert send.await_args is not None
    assert send.await_args.args[1].text == "New PR: Fix bug"
    assert send.await_args.args[1].chat_id == "42"


@pytest.mark.parametrize(
    "params",
    [
        {"text": "hi"},
        {"chat_id": "42"},
        {"chat_id": "", "text": "hi"},
        {"chat_id": "42", "text": ""},
        {"chat_id": "42", "text": "x" * 4097},
    ],
)
def test_bad_params_run_nothing(
    monkeypatch: pytest.MonkeyPatch, params: dict[str, str]
) -> None:
    send = AsyncMock()
    monkeypatch.setattr(reactions, "send_message", send)

    with pytest.raises(ValueError):
        asyncio.run(registry.run_reaction("telegram.send_message", params, user_id=1))

    send.assert_not_awaited()
