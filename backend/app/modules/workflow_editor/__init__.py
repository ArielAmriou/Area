"""Workflow editor module: saves a whole workflow (its action and its REActions).

It sits above the `workflows` and `hooks` modules, which cannot call each other
(`hooks` already uses `workflows` to run them).
"""

from .router import router

__all__ = ["router"]
