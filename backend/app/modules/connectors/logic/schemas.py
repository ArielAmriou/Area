from enum import StrEnum

from pydantic import BaseModel


class Operator(StrEnum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    IS_ODD = "is_odd"
    IS_EVEN = "is_even"


class IfJson(BaseModel):
    """`left <operator> right`. Both sides take placeholders, such as
    `{{previous.subject}}`, filled before the comparison. `is_odd` and
    `is_even` only test `left`: `right` is not needed for them."""

    left: str
    operator: Operator
    right: str = ""
