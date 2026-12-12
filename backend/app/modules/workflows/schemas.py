from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    enable: bool
    created_at: datetime
    updated_at: datetime
