from typing import Any

import httpx

from app.core.config import settings

from .schemas import TelegramJson

API_URL = "https://api.telegram.org/bot{token}/sendMessage"


class TelegramError(Exception):
    """The Telegram call failed. The message never contains the bot token."""


async def send_message(token: str, message: TelegramJson) -> int:
    """REAction: send a text message with the bot. Returns the id of the message.

    Telegram has the token in the URL: the original errors are dropped
    (`from None`) so the token never ends up in a log or an error message.
    """
    if not token:
        raise TelegramError("Telegram bot token is not set")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                API_URL.format(token=token),
                json={"chat_id": message.chat_id, "text": message.text},
            )
            response.raise_for_status()
        return int(response.json()["result"]["message_id"])
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        raise TelegramError(f"Telegram refused the message (HTTP {status})") from None
    except httpx.HTTPError:
        raise TelegramError("Telegram request failed") from None
    except KeyError, TypeError, ValueError:
        raise TelegramError("Telegram sent an unexpected answer") from None


async def run_send_message(
    params: TelegramJson, user_id: int, previous_node: dict[str, Any] | None
) -> dict[str, Any]:
    """`telegram.send_message`, as called by the REAction registry.

    `user_id` and `previous_node` are not used yet: the bot token still comes
    from the settings. Publishes `message_id`.
    """
    message_id = await send_message(settings.telegram_bot_token, params)
    return {"message_id": message_id}
