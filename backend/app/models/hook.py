from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Hook(Base):
    __tablename__ = "hooks"

    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE"), index=True
    )
    enable: Mapped[bool] = mapped_column(default=True, server_default=true())
    next_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
