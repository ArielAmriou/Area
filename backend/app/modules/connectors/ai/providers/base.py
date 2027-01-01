"""The interface every AI provider (Mistral, Groq, OpenAI...) implements.

A provider is a small stateless object: it knows how to talk to one vendor's
HTTP API and nothing else. It never reads the settings or the database. The
API key is given to each call, so where the key comes from (the environment
today, an encrypted table per user later) can change without touching a
provider. See `ai/credentials.py`.
"""

from abc import ABC, abstractmethod


class AIError(Exception):
    """An AI provider call failed.

    The message is safe to show or to log: it never contains the API key, nor
    the prompt. Providers raise it with `from None` for that reason (the
    original `httpx` error can carry the request headers).
    """


class AIProvider(ABC):
    """One AI vendor. To add one: subclass it and list it in `providers/__init__.py`."""

    key: str
    """Identifier stored in the workflow and used in the URLs (`"mistral"`)."""

    name: str
    """Name shown to the user (`"Mistral AI"`)."""

    paid_only_models: frozenset[str] = frozenset()
    """The models a free API key cannot use. None unless the provider says so."""

    @abstractmethod
    async def list_models(self, api_key: str) -> list[str]:
        """The ids of the models the user can pick (`["mistral-small-latest", ...]`).

        Only the models able to write text are returned, sorted.
        Raises `AIError` if the call fails.
        """

    @abstractmethod
    async def generate(self, api_key: str, model: str, prompt: str) -> str:
        """Send `prompt` to `model` and return the text of the answer.

        Raises `AIError` if the key is empty or refused, if the model does not
        exist, if the vendor is down or if its answer is not understood.
        """
