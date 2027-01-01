import asyncio
import functools
import json

import httpx
import pytest

from app.modules.connectors.ai import AIError
from app.modules.connectors.ai.providers import PROVIDERS, _http

KEY = "SECRET-MISTRAL-KEY"
provider = PROVIDERS["mistral"]


def _mock_mistral(
    monkeypatch: pytest.MonkeyPatch, handler: httpx.MockTransport
) -> None:
    """Make the provider talk to `handler` instead of the network."""
    monkeypatch.setattr(
        _http.httpx,
        "AsyncClient",
        functools.partial(httpx.AsyncClient, transport=handler),
    )


def _answer(content: object) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_generate_sends_the_prompt_and_returns_the_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _answer("Hello!")

    _mock_mistral(monkeypatch, httpx.MockTransport(handler))

    text = asyncio.run(provider.generate(KEY, "mistral-small-latest", "Say hi"))

    assert text == "Hello!"
    assert str(seen[0].url) == "https://api.mistral.ai/v1/chat/completions"
    assert seen[0].headers["Authorization"] == f"Bearer {KEY}"
    assert json.loads(seen[0].content) == {
        "model": "mistral-small-latest",
        "messages": [{"role": "user", "content": "Say hi"}],
    }


def test_generate_joins_the_text_chunks(monkeypatch: pytest.MonkeyPatch) -> None:
    chunks = [
        {"type": "thinking", "thinking": []},
        {"type": "text", "text": "Hello"},
        {"type": "text", "text": " world"},
    ]
    _mock_mistral(monkeypatch, httpx.MockTransport(lambda _: _answer(chunks)))

    assert asyncio.run(provider.generate(KEY, "m", "p")) == "Hello world"


@pytest.mark.parametrize("content", [None, "", [], [{"type": "thinking"}]])
def test_generate_without_text_raises(
    monkeypatch: pytest.MonkeyPatch, content: object
) -> None:
    _mock_mistral(monkeypatch, httpx.MockTransport(lambda _: _answer(content)))

    with pytest.raises(AIError):
        asyncio.run(provider.generate(KEY, "m", "p"))


def test_generate_with_an_unexpected_body_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    handler = httpx.MockTransport(lambda _: httpx.Response(200, json={"choices": []}))
    _mock_mistral(monkeypatch, handler)

    with pytest.raises(AIError, match="unexpected"):
        asyncio.run(provider.generate(KEY, "m", "p"))


def test_generate_without_a_key_calls_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("the network must not be called")

    _mock_mistral(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError, match="not set"):
        asyncio.run(provider.generate("", "m", "p"))


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, "key"),
        (402, "no API budget or subscription"),
        (404, "model"),
        (422, "422"),
        (429, "rate limit"),
        (500, "500"),
    ],
)
def test_http_errors_raise_without_the_key(
    monkeypatch: pytest.MonkeyPatch, status: int, expected: str
) -> None:
    body = {"detail": f"Bearer {KEY} is bad"}
    _mock_mistral(
        monkeypatch, httpx.MockTransport(lambda _: httpx.Response(status, json=body))
    )

    with pytest.raises(AIError) as error:
        asyncio.run(provider.generate(KEY, "m", "p"))

    assert expected in str(error.value)
    assert KEY not in str(error.value)
    assert error.value.__cause__ is None
    assert error.value.__suppress_context__


def test_network_error_raises_without_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot reach {request.headers['Authorization']}")

    _mock_mistral(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError) as error:
        asyncio.run(provider.generate(KEY, "m", "p"))

    assert KEY not in str(error.value)


def test_list_models_keeps_the_chat_models_sorted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cards = [
        {"id": "mistral-small-latest", "capabilities": {"completion_chat": True}},
        {"id": "mistral-embed", "capabilities": {"completion_chat": False}},
        {"id": "codestral-latest", "capabilities": {"completion_chat": True}},
        {
            "id": "old-model",
            "capabilities": {"completion_chat": True},
            "deprecation": "2026-01-01T00:00:00Z",
        },
    ]
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"object": "list", "data": cards})

    _mock_mistral(monkeypatch, httpx.MockTransport(handler))

    models = asyncio.run(provider.list_models(KEY))

    assert models == ["codestral-latest", "mistral-small-latest"]
    assert str(seen[0].url) == "https://api.mistral.ai/v1/models"


def test_list_models_with_an_unexpected_body_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _mock_mistral(
        monkeypatch, httpx.MockTransport(lambda _: httpx.Response(200, json=[]))
    )

    with pytest.raises(AIError, match="unexpected"):
        asyncio.run(provider.list_models(KEY))
