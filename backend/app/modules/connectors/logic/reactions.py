"""The condition node (`logic.if`): the rest of the workflow runs only if it is true."""

from typing import Any

from .schemas import IfJson, Operator


class StopWorkflow(Exception):
    """The condition is false: the next nodes must not run. This is not a failure."""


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
) -> dict[str, Any]:
    """Pass the previous output on unchanged if the condition is true.

    The next node can then still read the data of the node before the
    condition. Raises `StopWorkflow` if the condition is false.
    """
    if not is_true(params):
        raise StopWorkflow
    return dict(previous_node or {})
