from collections.abc import Iterator
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.modules.connectors.ai import PROVIDERS, AIError, router

from ....helpers import auth_header, login, register


@pytest.fixture(autouse=True)
def _empty_cache() -> Iterator[None]:
    router._models_cache.clear()
    yield
    router._models_cache.clear()


def _headers(client: TestClient) -> dict[str, str]:
    register(client, "alice@example.com")
    return auth_header(login(client, "alice@example.com"))


def _use_key(monkeypatch: pytest.MonkeyPatch, key: str) -> AsyncMock:
    get_key = AsyncMock(return_value=key)
    monkeypatch.setattr(router, "get_api_key", get_key)
    return get_key


def test_providers_are_listed(client: TestClient) -> None:
    response = client.get("/ai/providers", headers=_headers(client))

    assert response.status_code == 200
    assert response.json() == [
        {"key": "gemini", "name": "Google Gemini"},
        {"key": "groq", "name": "Groq"},
        {"key": "mistral", "name": "Mistral AI"},
    ]


def test_routes_need_a_login(client: TestClient) -> None:
    assert client.get("/ai/providers").status_code == 401
    assert client.get("/ai/providers/mistral/models").status_code == 401


def test_models_of_a_provider(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    get_key = _use_key(monkeypatch, "k")
    list_models = AsyncMock(return_value=["a-model", "b-model"])
    monkeypatch.setattr(PROVIDERS["mistral"], "list_models", list_models)

    response = client.get("/ai/providers/mistral/models", headers=_headers(client))

    assert response.status_code == 200
    assert response.json() == [
        {"id": "a-model", "paid_only": False},
        {"id": "b-model", "paid_only": False},
    ]
    list_models.assert_awaited_once_with("k")
    assert get_key.await_args is not None
    assert get_key.await_args.args[1] == "mistral"


def test_models_a_free_key_cannot_use_are_flagged(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_key(monkeypatch, "k")
    ids = [
        "gemini-2.5-computer-use-preview-10-2025",
        "gemini-3.1-pro-preview",
        "gemini-3.1-pro-preview-customtools",
        "gemini-3.1-pro-preview-other",
        "gemini-4-carbon",
        "gemini-4-neon",
        "gemini-flash-latest",
        "gemini-pro-latest",
    ]
    monkeypatch.setattr(PROVIDERS["gemini"], "list_models", AsyncMock(return_value=ids))

    response = client.get("/ai/providers/gemini/models", headers=_headers(client))

    # Every model stays listed; only the exact ids are flagged.
    assert [item["id"] for item in response.json()] == ids
    assert [item["id"] for item in response.json() if not item["paid_only"]] == [
        "gemini-3.1-pro-preview-other",
        "gemini-flash-latest",
    ]
    assert PROVIDERS["mistral"].paid_only_models == frozenset()
    assert PROVIDERS["groq"].paid_only_models == frozenset()


def test_models_are_cached(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_key(monkeypatch, "k")
    list_models = AsyncMock(return_value=["a-model"])
    monkeypatch.setattr(PROVIDERS["mistral"], "list_models", list_models)
    headers = _headers(client)

    client.get("/ai/providers/mistral/models", headers=headers)
    second = client.get("/ai/providers/mistral/models", headers=headers)

    assert second.json() == [{"id": "a-model", "paid_only": False}]
    list_models.assert_awaited_once()


def test_cache_expires(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_key(monkeypatch, "k")
    list_models = AsyncMock(return_value=["a-model"])
    monkeypatch.setattr(PROVIDERS["mistral"], "list_models", list_models)
    monkeypatch.setattr(router, "MODELS_CACHE_SECONDS", -1)
    headers = _headers(client)

    client.get("/ai/providers/mistral/models", headers=headers)
    client.get("/ai/providers/mistral/models", headers=headers)

    assert list_models.await_count == 2


def test_unknown_provider_is_a_404(client: TestClient) -> None:
    response = client.get("/ai/providers/nope/models", headers=_headers(client))

    assert response.status_code == 404


def test_no_key_is_a_503_and_calls_nothing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_key(monkeypatch, "")
    list_models = AsyncMock()
    monkeypatch.setattr(PROVIDERS["mistral"], "list_models", list_models)

    response = client.get("/ai/providers/mistral/models", headers=_headers(client))

    assert response.status_code == 503
    list_models.assert_not_awaited()


def test_provider_failure_is_a_502_and_is_not_cached(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_key(monkeypatch, "k")
    list_models = AsyncMock(side_effect=AIError("Mistral request failed (HTTP 500)"))
    monkeypatch.setattr(PROVIDERS["mistral"], "list_models", list_models)
    headers = _headers(client)

    response = client.get("/ai/providers/mistral/models", headers=headers)
    client.get("/ai/providers/mistral/models", headers=headers)

    assert response.status_code == 502
    assert response.json()["detail"] == "Mistral request failed (HTTP 500)"
    assert list_models.await_count == 2
