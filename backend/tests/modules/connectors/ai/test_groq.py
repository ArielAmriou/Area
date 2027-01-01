import asyncio
import functools
import json

import httpx
import pytest

from app.modules.connectors.ai import AIError
from app.modules.connectors.ai.providers import PROVIDERS, _http

KEY = "SECRET-GROQ-KEY"
provider = PROVIDERS["groq"]


def _mock(monkeypatch: pytest.MonkeyPatch, handler: httpx.MockTransport) -> None:
    """Make the provider talk to `handler` instead of the network."""
    monkeypatch.setattr(
        _http.httpx,
        "AsyncClient",
        functools.partial(httpx.AsyncClient, transport=handler),
    )


def _reply(monkeypatch: pytest.MonkeyPatch, status: int, body: object) -> None:
    _mock(monkeypatch, httpx.MockTransport(lambda _: httpx.Response(status, json=body)))


def _answer(content: object) -> dict[str, object]:
    return {"choices": [{"message": {"content": content, "reasoning": "hmm"}}]}


def test_generate_sends_the_prompt_and_returns_the_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_answer("Hello!"))

    _mock(monkeypatch, httpx.MockTransport(handler))

    text = asyncio.run(provider.generate(KEY, "openai/gpt-oss-20b", "Say hi"))

    assert text == "Hello!"
    assert str(seen[0].url) == "https://api.groq.com/openai/v1/chat/completions"
    assert seen[0].headers["Authorization"] == f"Bearer {KEY}"
    assert json.loads(seen[0].content) == {
        "model": "openai/gpt-oss-20b",
        "messages": [{"role": "user", "content": "Say hi"}],
    }


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (_answer(None), "empty"),
        (_answer(""), "empty"),
        (_answer([]), "empty"),
        ({"choices": []}, "unexpected"),
        ({}, "unexpected"),
        ([], "unexpected"),
    ],
)
def test_generate_without_text_raises(
    monkeypatch: pytest.MonkeyPatch, body: object, expected: str
) -> None:
    _reply(monkeypatch, 200, body)

    with pytest.raises(AIError, match=expected):
        asyncio.run(provider.generate(KEY, "m", "p"))


def test_without_a_key_nothing_is_called(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("the network must not be called")

    _mock(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError, match="not set"):
        asyncio.run(provider.generate("", "m", "p"))
    with pytest.raises(AIError, match="not set"):
        asyncio.run(provider.list_models(""))


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, "spend limit"),
        (401, "key"),
        (403, "permissions"),
        (404, "model"),
        (413, "too large"),
        (422, "422"),
        (429, "rate limit"),
        (498, "498"),
        (500, "500"),
    ],
)
def test_http_errors_raise_without_the_key(
    monkeypatch: pytest.MonkeyPatch, status: int, expected: str
) -> None:
    _reply(monkeypatch, status, {"error": {"message": f"Bearer {KEY} is bad"}})

    with pytest.raises(AIError) as error:
        asyncio.run(provider.generate(KEY, "m", "p"))

    assert expected in str(error.value)
    assert KEY not in str(error.value)
    assert error.value.__suppress_context__


def test_network_error_raises_without_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot reach {request.headers['Authorization']}")

    _mock(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError) as error:
        asyncio.run(provider.generate(KEY, "m", "p"))

    assert KEY not in str(error.value)


def test_a_body_that_is_not_json_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock(
        monkeypatch,
        httpx.MockTransport(lambda _: httpx.Response(200, text="<html>")),
    )

    with pytest.raises(AIError, match="unexpected"):
        asyncio.run(provider.generate(KEY, "m", "p"))


def test_list_models_keeps_the_active_text_models_sorted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ids = [
        "qwen/qwen3.8-27b",
        "whisper-large-v3",
        "distil-whisper-large-v3-en",
        "canopylabs/orpheus-v1-english",
        "playai-tts",
        "meta-llama/llama-guard-4-12b",
        "meta-llama/llama-prompt-guard-2-86m",
        "openai/gpt-oss-safeguard-20b",
        "openai/gpt-oss-20b",
    ]
    models: list[dict[str, object]] = [{"id": i, "active": True} for i in ids]
    models.append({"id": "old-model", "active": False})
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"object": "list", "data": models})

    _mock(monkeypatch, httpx.MockTransport(handler))

    assert asyncio.run(provider.list_models(KEY)) == [
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
    ]
    assert str(seen[0].url) == "https://api.groq.com/openai/v1/models"


@pytest.mark.parametrize("body", [[], {}, {"data": [{}]}, {"data": [1]}])
def test_list_models_with_an_unexpected_body_raises(
    monkeypatch: pytest.MonkeyPatch, body: object
) -> None:
    _reply(monkeypatch, 200, body)

    with pytest.raises(AIError, match="unexpected"):
        asyncio.run(provider.list_models(KEY))
