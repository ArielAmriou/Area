from typing import Any

from .credentials import get_api_key
from .providers import PROVIDERS, AIError
from .schemas import AIJson


async def generate_text(user_id: int, params: AIJson) -> str:
    """REAction: send the prompt to the chosen model and return its answer.

    Raises `AIError` if the user has no key for this provider or if the call fails.
    """
    api_key = await get_api_key(user_id, params.provider)
    if not api_key:
        raise AIError(f"No API key set for the AI provider {params.provider}")
    return await PROVIDERS[params.provider].generate(
        api_key, params.model, params.prompt
    )


async def run_generate_text(
    params: AIJson, user_id: int, previous_node: dict[str, Any] | None
) -> dict[str, Any]:
    """`ai.generate_text`, as called by the REAction registry.

    `previous_node` is not used: the previous output reaches the prompt through
    its placeholders. Publishes `text`, the answer of the AI.
    """
    return {"text": await generate_text(user_id, params)}
