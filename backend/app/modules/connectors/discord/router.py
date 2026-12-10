from fastapi import APIRouter, HTTPException, status

from app.core.config import settings

from .reactions import DiscordError, post_message
from .schemas import DiscordJson

router = APIRouter(prefix="/discord", tags=["discord"])


@router.post("/webhook", status_code=status.HTTP_204_NO_CONTENT)
async def discord_webhook(body: DiscordJson) -> None:
    """First draft. Will need changes when login and db are completed"""
    if not settings.discord_webhook_url:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Discord webhook not configured"
        )
    try:
        await post_message(settings.discord_webhook_url, body)
    except DiscordError:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Discord request failed"
        ) from None
