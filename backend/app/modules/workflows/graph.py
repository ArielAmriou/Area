"""Check the nodes and edges of a workflow before they are saved (ADR-0015).

A workflow is a tree that starts at the trigger: every node has exactly one
parent (the trigger or another node), and every node can be reached from the
trigger. An edge leaves from one of the branches its source declares.
"""

from collections.abc import Callable, Sequence
from typing import Literal

from pydantic import ValidationError

from app.models.edge import DEFAULT_BRANCH

from .schemas import TRIGGER, GraphEdge, GraphNode

TRIGGER_BRANCHES = (DEFAULT_BRANCH,)
"""The trigger has one output."""


class InvalidGraphError(ValueError):
    """A node or an edge of an update is wrong. `field` and `index` say which."""

    def __init__(
        self, field: Literal["nodes", "edges"], index: int, message: str
    ) -> None:
        super().__init__(message)
        self.field = field
        self.index = index
        self.message = message


def check_graph(
    nodes: Sequence[GraphNode],
    edges: Sequence[GraphEdge],
    validate: Callable[[str, dict], None],
    branches_of: Callable[[str], tuple[str, ...]],
) -> None:
    """Raise `InvalidGraphError` on the first wrong node or edge.

    - `validate(type, params)` checks a node against the registry and raises
      `ValueError` if it is unknown or its params are invalid.
    - `branches_of(type)` gives the branches of a node type.
    """
    types: dict[str, str] = {}
    for index, node in enumerate(nodes):
        if node.id == TRIGGER:
            raise InvalidGraphError("nodes", index, f"`{TRIGGER}` is reserved")
        if node.id in types:
            raise InvalidGraphError("nodes", index, f"duplicate id: {node.id}")
        _validate_node(index, node, validate)
        types[node.id] = node.type

    children: dict[str, list[str]] = {}
    has_parent: set[str] = set()
    for index, edge in enumerate(edges):
        if edge.source != TRIGGER and edge.source not in types:
            raise InvalidGraphError("edges", index, f"unknown source: {edge.source}")
        if edge.target not in types:
            raise InvalidGraphError("edges", index, f"unknown target: {edge.target}")
        if edge.source == edge.target:
            raise InvalidGraphError("edges", index, "a node cannot link to itself")
        branches = (
            TRIGGER_BRANCHES
            if edge.source == TRIGGER
            else branches_of(types[edge.source])
        )
        if edge.branch not in branches:
            raise InvalidGraphError(
                "edges",
                index,
                f"unknown branch `{edge.branch}`: {edge.source} has {', '.join(branches)}",
            )
        if edge.target in has_parent:
            raise InvalidGraphError(
                "edges", index, f"{edge.target} already has a parent"
            )
        has_parent.add(edge.target)
        children.setdefault(edge.source, []).append(edge.target)

    for index, node in enumerate(nodes):
        if node.id not in has_parent:
            raise InvalidGraphError(
                "nodes", index, "not linked: link it to the trigger or to another node"
            )

    reached = _reachable(children)
    for index, node in enumerate(nodes):
        if node.id not in reached:
            raise InvalidGraphError(
                "nodes", index, "in a loop: it cannot be reached from the trigger"
            )


def _validate_node(
    index: int, node: GraphNode, validate: Callable[[str, dict], None]
) -> None:
    try:
        validate(node.type, node.params)
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise InvalidGraphError("nodes", index, f"{where}: {first['msg']}") from None
    except ValueError as error:
        raise InvalidGraphError("nodes", index, str(error)) from None


def _reachable(children: dict[str, list[str]]) -> set[str]:
    """The ids of the nodes that can be reached from the trigger."""
    reached: set[str] = set()
    todo = list(children.get(TRIGGER, []))
    while todo:
        ref = todo.pop()
        if ref not in reached:
            reached.add(ref)
            todo.extend(children.get(ref, []))
    return reached
