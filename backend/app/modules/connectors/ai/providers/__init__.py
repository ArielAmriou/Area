"""The AI providers the AI node can use. Add a new vendor here, nowhere else."""

from .base import AIError, AIProvider
from .mistral import MistralProvider

PROVIDERS: dict[str, AIProvider] = {
    provider.key: provider for provider in (MistralProvider(),)
}

__all__ = ["PROVIDERS", "AIError", "AIProvider", "MistralProvider"]
