"""The HTTP call shared by the providers, so that errors are handled in one place."""

from collections.abc import Mapping
from typing import Any

import httpx

from .base import AIError

TIMEOUT = httpx.Timeout(60.0, connect=10.0)
"""An answer can take several seconds, the 5 seconds default of httpx is too short."""


async def request_json(
    vendor: str,
    method: str,
    url: str,
    *,
    headers: dict[str, str],
    status_messages: Mapping[int, str],
    params: dict[str, str] | None = None,
    json: dict[str, Any] | None = None,
) -> Any:
    """Call a vendor and return the decoded JSON.

    Raises `AIError` with a fixed message: `status_messages[status]` (prefixed by
    `vendor` and followed by the status) or a generic one. Nothing of the request
    or of the answer is copied into it, so the key cannot leak.
    """
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.request(
                method, url, headers=headers, params=params, json=json
            )
            response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        message = status_messages.get(status, "request failed")
        raise AIError(f"{vendor} {message} (HTTP {status})") from None
    except httpx.HTTPError:
        raise AIError(f"{vendor} request failed") from None
    except ValueError:
        raise AIError(f"{vendor} sent an unexpected answer") from None
