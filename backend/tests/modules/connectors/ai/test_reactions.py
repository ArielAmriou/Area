import asyncio
from unittest.mock import AsyncMock

import pytest

from app.core.config import settings
from app.modules.connectors import NodeResult, registry
from app.modules.connectors.ai import PROVIDERS, AIError, reactions


def _use_key(monkeypatch: pytest.MonkeyPatch, key: str) -> AsyncMock:
    get_key = AsyncMock(return_value=key)
    monkeypatch.setattr(reactions, "get_api_key", get_key)
    return get_key


def test_registry_runs_the_provider_and_publishes_the_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_key = _use_key(monkeypatch, "k")
    generate = AsyncMock(return_value="The answer")
    monkeypatch.setattr(PROVIDERS["mistral"], "generate", generate)
    params = {"provider": "mistral", "model": "mistral-small-latest", "prompt": "Hi"}

    result = asyncio.run(registry.run_reaction("ai.generate_text", params, user_id=7))

    assert result == NodeResult({"text": "The answer"}, "out")
    get_key.assert_awaited_once_with(7, "mistral")
    generate.assert_awaited_once_with("k", "mistral-small-latest", "Hi")


def test_the_prompt_receives_the_previous_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _use_key(monkeypatch, "k")
    generate = AsyncMock(return_value="ok")
    monkeypatch.setattr(PROVIDERS["mistral"], "generate", generate)
    params = {
        "provider": "mistral",
        "model": "m",
        "prompt": "Summarize {{previous.title}}",
    }

    asyncio.run(
        registry.run_reaction(
            "ai.generate_text", params, user_id=1, previous_node={"title": "AREA"}
        )
    )

    assert generate.await_args is not None
    assert generate.await_args.args[2] == "Summarize AREA"


def test_no_key_raises_and_calls_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_key(monkeypatch, "")
    generate = AsyncMock()
    monkeypatch.setattr(PROVIDERS["mistral"], "generate", generate)
    params = {"provider": "mistral", "model": "m", "prompt": "Hi"}

    with pytest.raises(AIError, match="No API key"):
        asyncio.run(registry.run_reaction("ai.generate_text", params, user_id=1))

    generate.assert_not_awaited()


@pytest.mark.parametrize("provider", ["gemini", "groq", "mistral"])
def test_every_provider_has_its_own_key(
    monkeypatch: pytest.MonkeyPatch, provider: str
) -> None:
    for name in ("gemini", "groq", "mistral"):
        monkeypatch.setattr(settings, f"{name}_api_key", f"{name}-key")
    generate = AsyncMock(return_value="ok")
    monkeypatch.setattr(PROVIDERS[provider], "generate", generate)
    params = {"provider": provider, "model": "m", "prompt": "Hi"}

    asyncio.run(registry.run_reaction("ai.generate_text", params, user_id=1))

    generate.assert_awaited_once_with(f"{provider}-key", "m", "Hi")


@pytest.mark.parametrize(
    "params",
    [
        {"provider": "nope", "model": "m", "prompt": "Hi"},
        {"provider": "mistral", "model": "", "prompt": "Hi"},
        {"provider": "mistral", "model": "m", "prompt": ""},
        {"provider": "mistral", "model": "m"},
    ],
)
def test_bad_params_are_refused_when_saving(params: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        registry.validate_reaction("ai.generate_text", params)
