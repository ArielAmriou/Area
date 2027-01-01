"""Where the API key of an AI provider comes from.

Today: the settings (`MISTRAL_API_KEY`, `GEMINI_API_KEY` and
`GROQ_API_KEY` in `.env`), the same keys for every user.
Later: an encrypted table with one key per user and per provider. That change
stays in this file: `get_api_key` is already async and already receives the
`user_id`, so the provider and the reaction do not change.
"""

from app.core.config import settings


async def get_api_key(user_id: int, provider: str) -> str:
    """The API key `user_id` uses for `provider`, or `""` if there is none.

    `user_id` is not used yet (see the module docstring).
    """
    keys = {
        "gemini": settings.gemini_api_key,
        "groq": settings.groq_api_key,
        "mistral": settings.mistral_api_key,
    }
    return keys.get(provider, "")
