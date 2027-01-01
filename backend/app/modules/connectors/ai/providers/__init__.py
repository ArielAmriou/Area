"""The AI providers the AI node can use.

To add a vendor: its file in this folder and its entry in `PROVIDERS`, plus its
API key in `ai/credentials.py`, `core/config.py` and `.env.example`.
"""

from .base import AIError, AIProvider
from .gemini import GeminiProvider
from .groq import GroqProvider
from .mistral import MistralProvider

PROVIDERS: dict[str, AIProvider] = {
    provider.key: provider
    for provider in (MistralProvider(), GeminiProvider(), GroqProvider())
}

__all__ = [
    "PROVIDERS",
    "AIError",
    "AIProvider",
    "GeminiProvider",
    "GroqProvider",
    "MistralProvider",
]
