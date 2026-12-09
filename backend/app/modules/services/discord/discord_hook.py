import httpx
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import settings

router = APIRouter(prefix="/webhook")


class DiscordJson(BaseModel):
    content: str | None = Field(default=None, max_length=2000)
    embeds: list[dict] | None = None
    components: list[dict] | None = None
    poll: dict | None = None
    allowed_mentions: dict | None = None


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def discord_webhook(body: DiscordJson) -> None:
    """First draft. Will need changes when login and db are completed"""
    if not settings.discord_webhook_url:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Discord webhook not configured"
        )
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.discord_webhook_url, json=body.model_dump(exclude_none=True)
            )
            response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Discord request failed"
        ) from None
