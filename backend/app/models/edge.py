from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

DEFAULT_BRANCH = "out"
"""The branch of a node with a single output."""


class Edge(Base):
    """A link from a node (or the trigger) to the next node of a workflow.

    `source_node_id` is NULL for an edge that starts at the trigger, which lives
    in `hooks`. `branch` is the output of the source node the edge leaves from
    (`out`, or `true` / `false` for `logic.if`). `target_node_id` is unique: a
    node has at most one parent, so the nodes of a workflow form a tree.
    """

    __tablename__ = "edges"

    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE"), index=True
    )
    source_node_id: Mapped[int | None] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), index=True
    )
    target_node_id: Mapped[int] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), unique=True
    )
    branch: Mapped[str] = mapped_column(
        String(50), default=DEFAULT_BRANCH, server_default=DEFAULT_BRANCH
    )
