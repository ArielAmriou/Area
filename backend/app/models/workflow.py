import enum
from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.hook import Json


class WorkflowStatus(enum.StrEnum):
    """The state of a run. `dead`: the process stopped while it was running."""

    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    DEAD = "dead"


class RunTrigger(enum.StrEnum):
    """What started a run: a hook event or the "run now" button."""

    HOOK = "hook"
    MANUAL = "manual"


class StepStatus(enum.StrEnum):
    """The state of one node in a run. `skipped`: a branch above it was not taken."""

    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(50))
    enable: Mapped[bool] = mapped_column(default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class WorkflowArchive(Base):
    """One run of a workflow: written when it starts, closed when it ends.

    Its steps (`workflow_run_steps`) say how each node of the run went.
    """

    __tablename__ = "workflows_archive"
    __table_args__ = (
        Index("ix_workflows_archive_workflow_id_start_at", "workflow_id", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE")
    )
    status: Mapped[WorkflowStatus] = mapped_column(
        Enum(
            WorkflowStatus,
            name="Workflow_status",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=WorkflowStatus.RUNNING,
        server_default=WorkflowStatus.RUNNING.value,
    )
    trigger: Mapped[RunTrigger] = mapped_column(
        Enum(
            RunTrigger,
            name="run_trigger",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=RunTrigger.HOOK,
        server_default=RunTrigger.HOOK.value,
    )
    event: Mapped[dict[str, Any]] = mapped_column(
        Json, default=dict, server_default=text("'{}'")
    )
    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WorkflowRunStep(Base):
    """How one node went in one run.

    The node is copied by `ref` and `type`, not linked by id: saving a workflow
    replaces its nodes, and the history must outlive them.
    """

    __tablename__ = "workflow_run_steps"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("workflows_archive.id", ondelete="CASCADE"), index=True
    )
    node_ref: Mapped[str] = mapped_column(String(64))
    type: Mapped[str] = mapped_column(String(100))
    status: Mapped[StepStatus] = mapped_column(
        Enum(
            StepStatus,
            name="step_status",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=StepStatus.RUNNING,
        server_default=StepStatus.RUNNING.value,
    )
    branch: Mapped[str | None] = mapped_column(String(50))
    output: Mapped[dict[str, Any] | None] = mapped_column(Json)
    error: Mapped[str | None] = mapped_column(Text)
    start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
