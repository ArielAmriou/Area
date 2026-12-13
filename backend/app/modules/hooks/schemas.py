from typing import Annotated, Any

from pydantic import BaseModel, Field


class ActionNode(BaseModel):
    """The action (trigger) of a workflow: its key (`timer.every`) and its JSON."""

    type: Annotated[str, Field(min_length=1, max_length=100)]
    params: dict[str, Any]
