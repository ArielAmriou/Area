from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.edge import DEFAULT_BRANCH

MAX_NODES = 50
"""Most REAction nodes in one workflow."""

TRIGGER = "trigger"
"""The `source` of an edge that starts at the trigger. No node can use this id."""

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]

Ref = Annotated[
    str, StringConstraints(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
]
"""The id of a node in its workflow, chosen by the client: letters, digits, `_`, `-`."""


class WorkflowCreate(BaseModel):
    name: Name


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    enable: bool
    created_at: datetime
    updated_at: datetime


class GraphNode(BaseModel):
    """One REAction of a workflow: its id, its key (`discord.post_message`) and its JSON."""

    id: Ref
    type: Annotated[str, Field(min_length=1, max_length=100)]
    params: dict[str, Any]


class GraphEdge(BaseModel):
    """A link from a node, or from the trigger (`"trigger"`), to the next node.

    `branch` is the output of the source the edge leaves from: `out` for most
    nodes, `true` or `false` for `logic.if` (see `branches` in `GET /reactions`).
    """

    source: Ref
    target: Ref
    branch: Annotated[str, Field(min_length=1, max_length=50)] = DEFAULT_BRANCH


class WorkflowUpdate(BaseModel):
    """The new content of a workflow. The nodes and edges replace all the old ones."""

    name: Name
    enable: bool | None = None
    nodes: Annotated[list[GraphNode], Field(max_length=MAX_NODES)]
    edges: Annotated[list[GraphEdge], Field(max_length=MAX_NODES)]


class WorkflowPatch(BaseModel):
    """Only the fields to change: the name, the switch, or both."""

    name: Name | None = None
    enable: bool | None = None


class WorkflowDetail(WorkflowRead):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
