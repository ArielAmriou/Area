"""Groq provider, over its REST API (https://console.groq.com/docs/api-reference).

Two endpoints are used, both with the header `Authorization: Bearer <key>`:

- `GET /openai/v1/models`: `{"data": [...]}`, each model with `id` and `active`.
- `POST /openai/v1/chat/completions`: body `{"model": ..., "messages": [...]}`,
  answer `{"choices": [{"message": {"content": ...}}]}`. The reasoning of a
  model, when returned apart in `message.reasoning`, is ignored.
"""

from typing import Any

from ._http import request_json
from .base import AIError, AIProvider

API_URL = "https://api.groq.com/openai/v1"

_NOT_TEXT = ("whisper", "orpheus", "tts", "guard")
"""The model list does not say what a model does. Speech-to-text (`whisper`),
text-to-speech (`orpheus`, `tts`) and moderation models (`guard`, which also
matches `safeguard`) are recognised by their id."""

STATUS_MESSAGES = {
    # Groq also answers 400 once the spend limit of the organisation is reached.
    400: "refused the request: check the model, the prompt and the spend limit",
    401: "refused the API key",
    403: "refused access: check the permissions of the key",
    404: "does not know this model",
    413: "refused the prompt: it is too large",
    422: "refused the request: check the model and the prompt",
    429: "rate limit reached, try again later",
}


class GroqProvider(AIProvider):
    key = "groq"
    name = "Groq"

    async def list_models(self, api_key: str) -> list[str]:
        data = await self._request("GET", "/models", api_key)
        try:
            return sorted(
                model["id"]
                for model in data["data"]
                if model.get("active", True)
                and not any(word in model["id"].lower() for word in _NOT_TEXT)
            )
        except KeyError, TypeError, AttributeError:
            raise AIError("Groq sent an unexpected answer") from None

    async def generate(self, api_key: str, model: str, prompt: str) -> str:
        data = await self._request(
            "POST",
            "/chat/completions",
            api_key,
            json={"model": model, "messages": [{"role": "user", "content": prompt}]},
        )
        try:
            content = data["choices"][0]["message"]["content"]
        except KeyError, IndexError, TypeError:
            raise AIError("Groq sent an unexpected answer") from None
        if not isinstance(content, str) or not content:
            raise AIError("Groq sent an empty answer")
        return content

    async def _request(
        self, method: str, path: str, api_key: str, json: dict[str, Any] | None = None
    ) -> Any:
        """Call Groq and return the decoded JSON. Raises `AIError`, never leaks the key."""
        if not api_key:
            raise AIError("Groq API key is not set")
        return await request_json(
            "Groq",
            method,
            API_URL + path,
            headers={"Authorization": f"Bearer {api_key}"},
            status_messages=STATUS_MESSAGES,
            json=json,
        )
