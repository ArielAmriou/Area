from datetime import datetime
import enum

from sqlalchemy import ForeignKey, Enum, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class JobStatus(enum.StrEnum):
    QUEUED = "queued"
    RUNNING = "running"

class JobKind(enum.StrEnum):
    HOOK = "hook"
    WORKFLOW = "workflow"

class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[JobKind] = mapped_column(
        Enum(JobKind, name="job_kind", values_callable=lambda e: [m.value for m in e]),
        default=JobKind.HOOK,
        server_default=JobKind.HOOK.value,
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status", values_callable=lambda e: [m.value for m in e]),
        default=JobStatus.QUEUED,
        server_default=JobStatus.QUEUED.value,
    )
    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
