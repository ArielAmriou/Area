"""Google Gemini provider, over its REST API (https://ai.google.dev/api).

Two endpoints are used, both with the header `x-goog-api-key: <key>` (never the
`?key=` query parameter: URLs end up in logs):

- `GET /v1beta/models`: paginated (`pageSize`, `pageToken`, `nextPageToken`).
  Each model has a `name` (`models/<id>`) and `supportedGenerationMethods`.
- `POST /v1beta/models/{id}:generateContent`: body `{"contents": [...]}`, answer
  `{"candidates": [{"content": {"parts": [{"text": ...}]}}]}`. A blocked prompt
  has no candidate but a `promptFeedback.blockReason`.
"""

import re
from typing import Any

from ._http import request_json
from .base import AIError, AIProvider

API_URL = "https://generativelanguage.googleapis.com/v1beta"

PAGE_SIZE = "1000"
"""The largest page `GET /models` gives."""

MAX_PAGES = 10
"""Stops the pagination if the vendor keeps sending a next page."""

_MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}")
"""The model id comes from the user and is put in the URL path: no `/`, `?`, `#`
or `%`, so it cannot call another endpoint, and at most 200 characters, so the
URL stays valid."""

_TEXT_FAMILIES = ("gemini-", "gemma-")
_NOT_TEXT = {"tts", "image", "banana", "transcribe", "omni"}
"""The model list does not say what a model writes. Speech, image, video and music
models also support `generateContent`, so they are recognised by their id."""

STATUS_MESSAGES = {
    400: "refused the request: check the API key, the model and the prompt",
    401: "refused the API key",
    402: "says the account has no API budget or subscription",
    403: "refused access: check the permissions and the billing of the key",
    404: "does not know this model",
    429: "rate limit or quota reached, try again later",
}


class GeminiProvider(AIProvider):
    key = "gemini"
    name = "Google Gemini"

    async def list_models(self, api_key: str) -> list[str]:
        ids: set[str] = set()
        params = {"pageSize": PAGE_SIZE}
        for _ in range(MAX_PAGES):
            data = await self._request("GET", "/models", api_key, params=params)
            try:
                # An empty list is left out of the answer, not sent as `[]`.
                for model in data.get("models", []):
                    model_id = model["name"].removeprefix("models/")
                    methods = model.get("supportedGenerationMethods", [])
                    if "generateContent" in methods and _writes_text(model_id):
                        ids.add(model_id)
                token = data.get("nextPageToken")
            except KeyError, TypeError, AttributeError:
                raise AIError("Gemini sent an unexpected answer") from None
            if not token:
                return sorted(ids)
            params = {"pageSize": PAGE_SIZE, "pageToken": str(token)}
        raise AIError("Gemini sent too many pages of models")

    async def generate(self, api_key: str, model: str, prompt: str) -> str:
        if not _MODEL_ID.fullmatch(model):
            raise AIError("Gemini does not accept this model id")
        data = await self._request(
            "POST",
            f"/models/{model}:generateContent",
            api_key,
            json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]},
        )
        try:
            if data.get("promptFeedback", {}).get("blockReason"):
                raise AIError("Gemini blocked the prompt")
            candidates = data.get("candidates")
            # A blocked answer has a candidate with a `finishReason` and no content.
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(
                part["text"]
                for part in parts
                if isinstance(part.get("text"), str) and not part.get("thought")
            )
        except KeyError, IndexError, TypeError, AttributeError:
            raise AIError("Gemini sent an unexpected answer") from None
        if not text:
            raise AIError("Gemini sent an empty answer: it may have been blocked")
        return text

    async def _request(
        self,
        method: str,
        path: str,
        api_key: str,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        """Call Gemini and return the decoded JSON. Raises `AIError`, never leaks the key."""
        if not api_key:
            raise AIError("Gemini API key is not set")
        return await request_json(
            "Gemini",
            method,
            API_URL + path,
            headers={"x-goog-api-key": api_key},
            status_messages=STATUS_MESSAGES,
            params=params,
            json=json,
        )


def _writes_text(model_id: str) -> bool:
    return model_id.startswith(_TEXT_FAMILIES) and not _NOT_TEXT.intersection(
        model_id.split("-")
    )
