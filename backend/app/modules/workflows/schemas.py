from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAX_REACTIONS = 50
"""Most REActions in one workflow."""

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]


class WorkflowCreate(BaseModel):
    name: Name


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    enable: bool
    created_at: datetime
    updated_at: datetime


class ReactionNode(BaseModel):
    """One REAction of a workflow: its key (`discord.post_message`) and its JSON."""

    type: Annotated[str, Field(min_length=1, max_length=100)]
    params: dict[str, Any]


class WorkflowUpdate(BaseModel):
    """The new content of a workflow. The REActions replace all the previous ones."""

    name: Name
    enable: bool | None = None
    reactions: Annotated[list[ReactionNode], Field(max_length=MAX_REACTIONS)]


class WorkflowDetail(WorkflowRead):
    reactions: list[ReactionNode]
