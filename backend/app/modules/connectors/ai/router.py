"""Routes of the AI node: the providers and the models the front lets the user pick.

The node itself (`ai.generate_text`) is listed by `GET /reactions`. These routes
fill the two drop-down lists of its settings: first the provider, then the model
of that provider (ADR-0017). Both need a login.
"""

import time

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.dependencies import CurrentUser

from .credentials import get_api_key
from .providers import PROVIDERS, AIError

router = APIRouter(prefix="/ai", tags=["ai"])

MODELS_CACHE_SECONDS = 300
"""How long the models of a provider are kept: asking the vendor on every click is slow."""

_models_cache: dict[tuple[int, str], tuple[float, list[ModelItem]]] = {}
"""`(user_id, provider)` -> (when it was stored, models). In memory, per process
(ADR-0009: one API process). The user is in the key because the API key will
soon be one per user, and the models listed depend on it."""


class ProviderItem(BaseModel):
    key: str
    """Value to put in the `provider` parameter of the node."""
    name: str
    """Name to show to the user."""


class ModelItem(BaseModel):
    id: str
    """Value to put in the `model` parameter of the node."""
    paid_only: bool
    """True when a free API key of the provider cannot use this model."""


@router.get("/providers")
def list_providers(_user: CurrentUser) -> list[ProviderItem]:
    """The AI providers a user can pick in the AI node, sorted by key."""
    return [
        ProviderItem(key=provider.key, name=provider.name)
        for _, provider in sorted(PROVIDERS.items())
    ]


@router.get(
    "/providers/{provider}/models",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Unknown provider"},
        status.HTTP_502_BAD_GATEWAY: {"description": "The provider call failed"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "No API key for it"},
    },
)
async def list_models(provider: str, user: CurrentUser) -> list[ModelItem]:
    """The models of `provider` that can answer a prompt, sorted by id.

    The answer is kept for a few minutes (`MODELS_CACHE_SECONDS`).
    """
    if provider not in PROVIDERS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown AI provider")

    cache_key = (user.id, provider)
    cached = _models_cache.get(cache_key)
    if cached is not None and time.monotonic() - cached[0] < MODELS_CACHE_SECONDS:
        return cached[1]

    api_key = await get_api_key(user.id, provider)
    if not api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "No API key for this AI provider"
        )
    try:
        ids = await PROVIDERS[provider].list_models(api_key)
    except AIError as error:
        # The message of an AIError never contains the key.
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(error)) from None

    paid_only = PROVIDERS[provider].paid_only_models
    models = [
        ModelItem(id=model_id, paid_only=model_id in paid_only) for model_id in ids
    ]
    _models_cache[cache_key] = (time.monotonic(), models)
    return models
