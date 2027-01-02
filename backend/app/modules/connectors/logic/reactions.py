"""The condition node (`logic.if`): the next nodes run only if it is true.

It has a single branch, `true`. A false condition ends the path. An "else"
(`false` branch) may come later: declare it in the registry and return it here.
"""

from typing import Any

from ..result import NodeResult
from .schemas import IfJson, Operator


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


def is_true(params: IfJson) -> bool:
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
    """Pass the previous output on unchanged, on the `true` branch.

    The next nodes can then still read the data of the node before the
    condition. If the condition is false, the path ends (`branch=None`): that
    is not a failure.
    """
    branch = "true" if is_true(params) else None
    return NodeResult(dict(previous_node or {}), branch)
