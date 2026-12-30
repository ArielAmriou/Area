"""The condition node (`logic.if`): if / else if / else.

Its branches are `true` (the `if`), `else_if_1`, `else_if_2`... (one per
`else if`) and `false` (the `else`). The nodes on the branch taken run. A
branch with no node ends the path, so an `if` with nothing on `false` works as
"continue only if".
"""

from typing import Any

from ..result import NodeResult
from .schemas import Condition, IfJson, Operator, else_if_branches


def _number(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"not a number: {text}") from None


def _whole_number(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"not a whole number: {text}") from None


def is_true(params: Condition) -> bool:
    """Compare `left` and `right` as texts, or as numbers for greater/less than.
    `is_odd` and `is_even` test `left` alone, as a whole number.

    Raises `ValueError` if a side of a number comparison is not a number.
    """
    left, right = params.left, params.right
    match params.operator:
        case Operator.EQUALS:
            return left == right
        case Operator.NOT_EQUALS:
            return left != right
        case Operator.CONTAINS:
            return right in left
        case Operator.NOT_CONTAINS:
            return right not in left
        case Operator.GREATER_THAN:
            return _number(left) > _number(right)
        case Operator.LESS_THAN:
            return _number(left) < _number(right)
        case Operator.IS_ODD:
            return _whole_number(left) % 2 == 1
        case Operator.IS_EVEN:
            return _whole_number(left) % 2 == 0


async def run_if(
    params: IfJson, user_id: int, previous_node: dict[str, Any] | None
) -> NodeResult:
    """Pass the previous output on unchanged, on the branch of the first true
    condition: `true`, `else_if_<n>`, or `false` if none is true.

    The next nodes can then still read the data of the node before the
    condition. A false condition is not a failure. The conditions after the
    first true one are not tested: an error in them does not count.
    """
    branch = "false"
    names = ["true", *else_if_branches(len(params.else_ifs))]
    for name, condition in zip(names, [params, *params.else_ifs], strict=True):
        if is_true(condition):
            branch = name
            break
    return NodeResult(dict(previous_node or {}), branch)
