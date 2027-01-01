from pydantic import BaseModel, Field, field_validator

from .providers import PROVIDERS


class AIJson(BaseModel):
    """`ai.generate_text`: which AI answers, and what it is asked.

    `prompt` may contain placeholders such as `{{previous.title}}`, filled
    before the call (see `link_previous_to_next.py`).
    """

    provider: str = Field(
        description="AI provider key, see `GET /ai/providers` (for example `mistral`)."
    )
    model: str = Field(
        min_length=1,
        description="Model of the provider, see `GET /ai/providers/{provider}/models`.",
    )
    prompt: str = Field(
        min_length=1,
        max_length=32000,
        description="The text sent to the AI (1 to 32000 characters).",
    )

    @field_validator("provider")
    @classmethod
    def _known_provider(cls, value: str) -> str:
        """Reject an unknown provider when the workflow is saved, not when it runs."""
        if value not in PROVIDERS:
            raise ValueError(f"unknown AI provider: {value}")
        return value
