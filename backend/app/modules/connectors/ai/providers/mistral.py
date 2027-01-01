"""Mistral AI provider, over its REST API (https://docs.mistral.ai/api/).

Two endpoints are used, both with the header `Authorization: Bearer <key>`:

- `GET /v1/models`: the models of the account, each with a `capabilities`
  object. Only those with `completion_chat` can answer a prompt.
- `POST /v1/chat/completions`: body `{"model": ..., "messages": [...]}`, answer
  `{"choices": [{"message": {"content": ...}}]}`.
"""

from typing import Any

from ._http import request_json
from .base import AIError, AIProvider

API_URL = "https://api.mistral.ai/v1"

STATUS_MESSAGES = {
    401: "refused the API key",
    402: "says the account has no API budget or subscription",
    404: "does not know this model",
    422: "refused the request: check the model and the prompt",
    429: "rate limit reached, try again later",
}


class MistralProvider(AIProvider):
    key = "mistral"
    name = "Mistral AI"

    async def list_models(self, api_key: str) -> list[str]:
        data = await self._request("GET", "/models", api_key)
        try:
            return sorted(
                card["id"]
                for card in data["data"]
                if card.get("capabilities", {}).get("completion_chat")
                and not card.get("deprecation")
            )
        except KeyError, TypeError, AttributeError:
            raise AIError("Mistral sent an unexpected answer") from None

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
            raise AIError("Mistral sent an unexpected answer") from None
        text = _text_of(content)
        if not text:
            raise AIError("Mistral sent an empty answer")
        return text

    async def _request(
        self, method: str, path: str, api_key: str, json: dict[str, Any] | None = None
    ) -> Any:
        """Call Mistral and return the decoded JSON. Raises `AIError`, never leaks the key."""
        if not api_key:
            raise AIError("Mistral API key is not set")
        return await request_json(
            "Mistral",
            method,
            API_URL + path,
            headers={"Authorization": f"Bearer {api_key}"},
            status_messages=STATUS_MESSAGES,
            json=json,
        )


def _text_of(content: Any) -> str:
    """The text of a message: a string, or a list of chunks (`{"type": "text", ...}`)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            chunk["text"]
            for chunk in content
            if isinstance(chunk, dict)
            and chunk.get("type") == "text"
            and isinstance(chunk.get("text"), str)
        )
    return ""
