from typing import Any

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.hook import Json


class Node(Base):
    """A REAction of a workflow. The edges (`edges` table) link the nodes into a tree."""

    __tablename__ = "nodes"
    __table_args__ = (
        UniqueConstraint("workflow_id", "ref", name="uq_nodes_workflow_id_ref"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE"), index=True
    )
    ref: Mapped[str] = mapped_column(String(64))
    """Id chosen by the client, unique in the workflow and kept across saves."""
    type: Mapped[str] = mapped_column(String(100))
    params: Mapped[dict[str, Any]] = mapped_column(Json)
