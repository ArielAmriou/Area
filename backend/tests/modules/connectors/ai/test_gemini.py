import asyncio
import functools
import json

import httpx
import pytest

from app.modules.connectors.ai import AIError
from app.modules.connectors.ai.providers import PROVIDERS, _http

KEY = "SECRET-GEMINI-KEY"
provider = PROVIDERS["gemini"]


def _mock(monkeypatch: pytest.MonkeyPatch, handler: httpx.MockTransport) -> None:
    """Make the provider talk to `handler` instead of the network."""
    monkeypatch.setattr(
        _http.httpx,
        "AsyncClient",
        functools.partial(httpx.AsyncClient, transport=handler),
    )


def _reply(monkeypatch: pytest.MonkeyPatch, status: int, body: object) -> None:
    _mock(monkeypatch, httpx.MockTransport(lambda _: httpx.Response(status, json=body)))


def _model(name: str, method: str = "generateContent") -> dict[str, object]:
    return {"name": f"models/{name}", "supportedGenerationMethods": [method]}


def test_generate_sends_the_key_in_a_header_and_returns_the_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[httpx.Request] = []
    parts = [
        {"text": "thinking...", "thought": True},
        {"text": "Hello"},
        {"text": " world"},
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": parts}}]})

    _mock(monkeypatch, httpx.MockTransport(handler))

    text = asyncio.run(provider.generate(KEY, "gemini-2.5-flash", "Say hi"))

    assert text == "Hello world"
    assert str(seen[0].url) == (
        "https://generativelanguage.googleapis.com/v1beta"
        "/models/gemini-2.5-flash:generateContent"
    )
    assert seen[0].headers["x-goog-api-key"] == KEY
    assert json.loads(seen[0].content) == {
        "contents": [{"role": "user", "parts": [{"text": "Say hi"}]}]
    }


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"promptFeedback": {"blockReason": "SAFETY"}}, "blocked the prompt"),
        ({"candidates": [{"finishReason": "SAFETY"}]}, "empty answer"),
        ({"candidates": [{"content": {"role": "model"}}]}, "empty answer"),
        (
            {"candidates": [{"content": {"parts": [{"text": "x", "thought": True}]}}]},
            "empty answer",
        ),
        ({}, "unexpected"),
        ({"candidates": []}, "unexpected"),
        ([], "unexpected"),
    ],
)
def test_generate_without_text_raises(
    monkeypatch: pytest.MonkeyPatch, body: object, expected: str
) -> None:
    _reply(monkeypatch, 200, body)

    with pytest.raises(AIError, match=expected):
        asyncio.run(provider.generate(KEY, "gemini-2.5-flash", "p"))


@pytest.mark.parametrize(
    "model",
    [
        "",
        "..",
        "../files",
        "a/b",
        "m?key=x",
        "m#f",
        "m%2F",
        "m:delete",
        "m\n",
        "m" * 201,
        "m" * 100_000,
    ],
)
def test_a_model_id_that_could_change_the_url_is_refused(
    monkeypatch: pytest.MonkeyPatch, model: str
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("the network must not be called")

    _mock(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError, match="model id"):
        asyncio.run(provider.generate(KEY, model, "p"))


def test_without_a_key_nothing_is_called(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("the network must not be called")

    _mock(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError, match="not set"):
        asyncio.run(provider.generate("", "gemini-2.5-flash", "p"))
    with pytest.raises(AIError, match="not set"):
        asyncio.run(provider.list_models(""))


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, "400"),
        (401, "key"),
        (402, "no API budget or subscription"),
        (403, "permissions"),
        (404, "model"),
        (429, "quota"),
        (500, "500"),
    ],
)
def test_http_errors_raise_without_the_key(
    monkeypatch: pytest.MonkeyPatch, status: int, expected: str
) -> None:
    _reply(monkeypatch, status, {"error": {"message": f"{KEY} is bad"}})

    with pytest.raises(AIError) as error:
        asyncio.run(provider.generate(KEY, "gemini-2.5-flash", "p"))

    assert expected in str(error.value)
    assert KEY not in str(error.value)
    assert error.value.__suppress_context__


def test_network_error_raises_without_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout(f"timeout with {KEY}")

    _mock(monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(AIError) as error:
        asyncio.run(provider.generate(KEY, "gemini-2.5-flash", "p"))

    assert KEY not in str(error.value)


def test_list_models_follows_the_pages_and_keeps_the_text_models(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pages: dict[str | None, dict[str, object]] = {
        None: {
            "models": [
                _model("gemini-b"),
                _model("gemini-embedding", "embedContent"),
                _model("gemini-b-preview-tts"),
                _model("gemini-b-image"),
                _model("gemini-nano-banana-3"),
                _model("gemini-3.5-transcribe"),
                _model("gemini-omni-1.2-flash"),
                _model("lyria-3"),
            ],
            "nextPageToken": "next",
        },
        "next": {"models": [_model("gemma-a")]},
    }
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=pages[request.url.params.get("pageToken")])

    _mock(monkeypatch, httpx.MockTransport(handler))

    assert asyncio.run(provider.list_models(KEY)) == ["gemini-b", "gemma-a"]
    assert len(seen) == 2
    assert all(KEY not in str(request.url) for request in seen)
    assert seen[1].headers["x-goog-api-key"] == KEY


def test_list_models_hides_only_the_models_closed_to_new_users(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.5-pro",
        "gemini-4-argon",
    ]
    variants = ["gemini-2.5-flash-preview-09-2025", "gemini-2.5-pro-latest"]
    _reply(monkeypatch, 200, {"models": [_model(name) for name in closed + variants]})

    assert asyncio.run(provider.list_models(KEY)) == sorted(variants)


def test_list_models_can_be_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    _reply(monkeypatch, 200, {})

    assert asyncio.run(provider.list_models(KEY)) == []


def test_list_models_stops_on_endless_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    _reply(monkeypatch, 200, {"models": [], "nextPageToken": "again"})

    with pytest.raises(AIError, match="too many pages"):
        asyncio.run(provider.list_models(KEY))


@pytest.mark.parametrize("body", [[], {"models": [{}]}, {"models": 1}])
def test_list_models_with_an_unexpected_body_raises(
    monkeypatch: pytest.MonkeyPatch, body: object
) -> None:
    _reply(monkeypatch, 200, body)

    with pytest.raises(AIError, match="unexpected"):
        asyncio.run(provider.list_models(KEY))
