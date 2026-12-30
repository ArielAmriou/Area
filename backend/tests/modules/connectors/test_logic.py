"""The condition node `logic.if`, run through the registry."""

import asyncio
from typing import Any

import pytest

from app.modules.connectors import NodeResult, registry


def run_if(
    left: str, operator: str, right: str, previous: dict[str, Any] | None = None
) -> NodeResult:
    params = {"left": left, "operator": operator, "right": right}
    return asyncio.run(registry.run_reaction("logic.if", params, 1, previous))


@pytest.mark.parametrize(
    ("left", "operator", "right"),
    [
        ("invoice", "equals", "invoice"),
        ("invoice", "not_equals", "school"),
        ("Your invoice of May", "contains", "invoice"),
        ("Your invoice of May", "not_contains", "school"),
        ("10", "greater_than", "9.5"),
        ("-3", "less_than", "2"),
        ("37", "is_odd", ""),
        ("-3", "is_odd", ""),
        ("0", "is_even", ""),
    ],
)
def test_true_condition_passes_the_previous_output_on_its_true_branch(
    left: str, operator: str, right: str
) -> None:
    previous = {"subject": "Invoice", "n": 3}

    assert run_if(left, operator, right, previous) == NodeResult(previous, "true")


@pytest.mark.parametrize(
    ("left", "operator", "right"),
    [
        ("invoice", "equals", "Invoice"),
        ("a", "not_equals", "a"),
        ("hello", "contains", "bye"),
        ("hello", "not_contains", "ell"),
        ("2", "greater_than", "10"),
        ("10", "less_than", "2"),
        ("36", "is_odd", ""),
        ("7", "is_even", ""),
    ],
)
def test_false_condition_passes_the_previous_output_on_its_false_branch(
    left: str, operator: str, right: str
) -> None:
    previous = {"subject": "Invoice"}

    assert run_if(left, operator, right, previous) == NodeResult(previous, "false")


def test_placeholders_are_filled_before_the_comparison() -> None:
    previous = {"subject": "New invoice"}

    assert (
        run_if("{{previous.subject}}", "contains", "invoice", previous).branch == "true"
    )
    assert (
        run_if("{{previous.subject}}", "contains", "school", previous).branch == "false"
    )


def test_no_previous_node_gives_an_empty_output() -> None:
    assert run_if("a", "equals", "a").output == {}


def test_number_comparison_of_a_text_is_an_error() -> None:
    with pytest.raises(ValueError, match="not a number"):
        run_if("abc", "greater_than", "1")


def test_unknown_operator_is_refused_on_save() -> None:
    with pytest.raises(ValueError):
        registry.validate_reaction(
            "logic.if", {"left": "a", "operator": "matches", "right": "a"}
        )


@pytest.mark.parametrize("left", ["abc", "3.5", ""])
def test_parity_of_a_non_whole_number_is_an_error(left: str) -> None:
    with pytest.raises(ValueError, match="not a whole number"):
        run_if(left, "is_odd", "")


def test_right_is_optional() -> None:
    params = {"left": "{{previous.minute}}", "operator": "is_odd"}

    registry.validate_reaction("logic.if", params)
    odd = asyncio.run(registry.run_reaction("logic.if", params, 1, {"minute": 37}))
    even = asyncio.run(registry.run_reaction("logic.if", params, 1, {"minute": 36}))
    assert odd == NodeResult({"minute": 37}, "true")
    assert even == NodeResult({"minute": 36}, "false")


def run_else_ifs(
    left: str, else_ifs: list[dict[str, str]], previous: dict[str, Any] | None = None
) -> NodeResult:
    params = {"left": left, "operator": "equals", "right": "a", "else_ifs": else_ifs}
    return asyncio.run(registry.run_reaction("logic.if", params, 1, previous))


ELSE_IFS = [
    {"left": "{{previous.n}}", "operator": "equals", "right": "b"},
    {"left": "{{previous.n}}", "operator": "equals", "right": "c"},
]


@pytest.mark.parametrize(
    ("value", "branch"),
    [("a", "true"), ("b", "else_if_1"), ("c", "else_if_2"), ("d", "false")],
)
def test_the_first_true_condition_gives_the_branch(value: str, branch: str) -> None:
    previous = {"n": value}

    result = run_else_ifs("{{previous.n}}", ELSE_IFS, previous)

    assert result == NodeResult(previous, branch)


def test_conditions_after_the_first_true_one_are_not_tested() -> None:
    broken = [{"left": "abc", "operator": "greater_than", "right": "1"}]

    assert run_else_ifs("a", broken).branch == "true"
    with pytest.raises(ValueError, match="not a number"):
        run_else_ifs("x", broken)


def test_branches_follow_the_else_ifs() -> None:
    params = {"left": "a", "operator": "equals", "else_ifs": ELSE_IFS}

    assert registry.reaction_branches("logic.if", params) == (
        "true",
        "else_if_1",
        "else_if_2",
        "false",
    )
    assert registry.reaction_branches("logic.if", {**params, "else_ifs": []}) == (
        "true",
        "false",
    )


def test_too_many_else_ifs_are_refused() -> None:
    params = {"left": "a", "operator": "equals", "else_ifs": [ELSE_IFS[0]] * 51}

    with pytest.raises(ValueError):
        registry.validate_reaction("logic.if", params)
