"""drop jobs table: hooks are queued in memory

Revision ID: f1a2b3c4d5e6
Revises: e7604c0b1b86
Create Date: 2026-12-10 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: str | Sequence[str] | None = "e7604c0b1b86"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Dropping the table also drops its indexes and foreign keys.
    op.drop_table("jobs")
    postgresql.ENUM(name="job_kind").drop(op.get_bind())
    postgresql.ENUM(name="job_status").drop(op.get_bind())


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("workflow_id", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM("queued", "running", name="job_status"),
            server_default="queued",
            nullable=False,
        ),
        sa.Column(
            "start_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "kind",
            postgresql.ENUM("hook", "workflow", name="job_kind"),
            server_default="hook",
            nullable=False,
        ),
        sa.Column("hook_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflows.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["hook_id"], ["hooks.id"], name="jobs_hook_id_fkey", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_jobs_workflow_id"), "jobs", ["workflow_id"], unique=False)
    op.create_index(
        "uq_jobs_pending_hook",
        "jobs",
        ["hook_id"],
        unique=True,
        postgresql_where=sa.text("kind = 'hook'"),
    )
