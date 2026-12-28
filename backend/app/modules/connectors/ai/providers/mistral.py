"""Mistral AI provider, over its REST API (https://docs.mistral.ai/api/).

Two endpoints are used, both with the header `Authorization: Bearer <key>`:

- `GET /v1/models`: the models of the account, each with a `capabilities`
  object. Only those with `completion_chat` can answer a prompt.
- `POST /v1/chat/completions`: body `{"model": ..., "messages": [...]}`, answer
  `{"choices": [{"message": {"content": ...}}]}`.
"""

from typing import Any

import httpx

from .base import AIError, AIProvider

API_URL = "https://api.mistral.ai/v1"

TIMEOUT = httpx.Timeout(60.0, connect=10.0)
"""An answer can take several seconds, the 5 seconds default of httpx is too short."""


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
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                response = await client.request(
                    method,
                    API_URL + path,
                    json=json,
                    headers={"Authorization": f"Bearer {api_key}"},
                )
                response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as error:
            raise AIError(_status_message(error.response.status_code)) from None
        except httpx.HTTPError:
            raise AIError("Mistral request failed") from None
        except ValueError:
            raise AIError("Mistral sent an unexpected answer") from None


def _status_message(status: int) -> str:
    if status == 401:
        return "Mistral refused the API key (HTTP 401)"
    if status == 404:
        return "Mistral does not know this model (HTTP 404)"
    if status == 422:
        return "Mistral refused the request: check the model and the prompt (HTTP 422)"
    if status == 429:
        return "Mistral rate limit reached, try again later (HTTP 429)"
    return f"Mistral request failed (HTTP {status})"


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
