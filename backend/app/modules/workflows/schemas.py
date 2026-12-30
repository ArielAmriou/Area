from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.edge import DEFAULT_BRANCH
from app.models.workflow import RunTrigger, StepStatus, WorkflowStatus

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


class RunRead(BaseModel):
    """One run of a workflow, as the history lists it.

    `status`: `running` while it goes, then `success`, `failed` (a node failed)
    or `dead` (the server stopped during the run). `trigger`: `hook` (an event
    of the action) or `manual` (`POST /workflows/{id}/run`). `end_at` is null
    while the run goes.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    workflow_id: int
    status: WorkflowStatus
    trigger: RunTrigger
    start_at: datetime
    end_at: datetime | None


class StepRead(BaseModel):
    """How one node went in a run.

    `node_ref` and `type` are those of the node when it ran: the workflow may
    have changed since. `status`: `running`, `success`, `failed` (see `error`)
    or `skipped` (it did not run: a branch above was not taken, or a node above
    failed; `start_at` is then null). `branch`: the output the node took (`out`,
    `true`...), null if it failed or ended its path. `output`: what the node
    returned; `{"truncated": true, "size": <bytes>}` if it was too large.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    node_ref: str
    type: str
    status: StepStatus
    branch: str | None
    output: dict[str, Any] | None
    error: str | None
    start_at: datetime | None
    end_at: datetime | None


class RunDetail(RunRead):
    """A run with the event it got and its steps, in the order the nodes started.

    The skipped steps come last.
    """

    event: dict[str, Any]
    steps: list[StepRead]
