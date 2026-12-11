from typing import Any

import httpx

from app.core.config import settings

from .schemas import DiscordJson


class DiscordError(Exception):
    """The Discord webhook call failed. The message never contains the webhook URL."""


async def post_message(webhook_url: str, message: DiscordJson) -> None:
    """REAction: send a message through a Discord webhook."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook_url, json=message.model_dump(exclude_none=True)
            )
            response.raise_for_status()
    except httpx.HTTPError:
        # "from None": the original error contains the secret webhook URL
        raise DiscordError("Discord request failed") from None


async def run_post_message(
    params: DiscordJson, user_id: int, previous_node: dict[str, Any] | None
) -> dict[str, Any]:
    """`discord.post_message`, as called by the REAction registry.

    `user_id` and `previous_node` are not used yet: the webhook URL still comes
    from the settings. Publishes nothing.
    """
    await post_message(settings.discord_webhook_url, params)
    return {}
