from enum import StrEnum

from pydantic import BaseModel, Field


class Operator(StrEnum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    IS_ODD = "is_odd"
    IS_EVEN = "is_even"


class Condition(BaseModel):
    """`left <operator> right`. Both sides take placeholders, such as
    `{{previous.subject}}`, filled before the comparison. `is_odd` and
    `is_even` only test `left`: `right` is not needed for them."""

    left: str
    operator: Operator
    right: str = ""


MAX_ELSE_IFS = 50
"""As many as the nodes of a workflow: more branches could not all be used."""


class IfJson(Condition):
    """The `if` condition, then the `else if` conditions, tested in order.

    The first true one gives the branch: `true` for the `if`, `else_if_<n>`
    for the n-th `else if` (from 1), `false` if none is true (the `else`).
    """

    else_ifs: list[Condition] = Field(
        default=[],
        max_length=MAX_ELSE_IFS,
        title="Else if",
        description=(
            "Tested in order when the conditions above are false. "
            "Each one has its own branch."
        ),
    )


def if_branches(params: IfJson) -> tuple[str, ...]:
    """The branches of a `logic.if` with these params, in the order they are tested."""
    return ("true", *else_if_branches(len(params.else_ifs)), "false")


def else_if_branches(count: int) -> list[str]:
    return [f"else_if_{n}" for n in range(1, count + 1)]
