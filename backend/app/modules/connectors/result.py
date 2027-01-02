"""What a REAction gives back to the runner (ADR-0015)."""

from dataclasses import dataclass
from typing import Any

from app.models.edge import DEFAULT_BRANCH


@dataclass(frozen=True)
class NodeResult:
    """The output of a node and the branch the next nodes run from.

    Most REActions return a plain `dict`: the registry wraps it on `out`. A
    REAction that chooses its branch (`logic.if`) returns a `NodeResult`.
    `branch=None` ends the path: no node after this one runs, and that is not a
    failure (a false `logic.if`).
    """

    output: dict[str, Any]
    branch: str | None = DEFAULT_BRANCH
