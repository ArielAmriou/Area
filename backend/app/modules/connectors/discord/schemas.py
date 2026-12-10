from pydantic import BaseModel, Field


class DiscordJson(BaseModel):
    content: str | None = Field(default=None, max_length=2000)
    embeds: list[dict] | None = None
    components: list[dict] | None = None
    poll: dict | None = None
    allowed_mentions: dict | None = None
