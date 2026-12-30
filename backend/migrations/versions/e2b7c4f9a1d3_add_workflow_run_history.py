"""add workflow run history

`workflows_archive` becomes the run record: it gets what started the run and
the event it got. The new `workflow_run_steps` table holds one row per node of
a run, with its status, branch, output and error.

Revision ID: e2b7c4f9a1d3
Revises: d4e8b2f6a1c9
Create Date: 2026-12-28 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "e2b7c4f9a1d3"
down_revision: str | Sequence[str] | None = "d4e8b2f6a1c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    run_trigger = postgresql.ENUM("hook", "manual", name="run_trigger")
    run_trigger.create(op.get_bind())
    op.add_column(
        "workflows_archive",
        sa.Column(
            "trigger",
            postgresql.ENUM(name="run_trigger", create_type=False),
            server_default="hook",
            nullable=False,
        ),
    )
    op.add_column(
        "workflows_archive",
        sa.Column(
            "event",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    # The history is listed per workflow, newest first: this index replaces
    # the one on workflow_id alone.
    op.drop_index(
        op.f("ix_workflows_archive_workflow_id"), table_name="workflows_archive"
    )
    op.create_index(
        "ix_workflows_archive_workflow_id_start_at",
        "workflows_archive",
        ["workflow_id", "start_at"],
    )

    op.create_table(
        "workflow_run_steps",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("node_ref", sa.String(length=64), nullable=False),
        sa.Column("type", sa.String(length=100), nullable=False),
        sa.Column(
            "status",
            sa.Enum("running", "success", "failed", "skipped", name="step_status"),
            server_default="running",
            nullable=False,
        ),
        sa.Column("branch", sa.String(length=50), nullable=True),
        sa.Column("output", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["run_id"], ["workflows_archive.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_workflow_run_steps_run_id"), "workflow_run_steps", ["run_id"]
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_workflow_run_steps_run_id"), table_name="workflow_run_steps")
    op.drop_table("workflow_run_steps")
    postgresql.ENUM(name="step_status").drop(op.get_bind(), checkfirst=True)

    op.drop_index(
        "ix_workflows_archive_workflow_id_start_at", table_name="workflows_archive"
    )
    op.create_index(
        op.f("ix_workflows_archive_workflow_id"), "workflows_archive", ["workflow_id"]
    )
    op.drop_column("workflows_archive", "event")
    op.drop_column("workflows_archive", "trigger")
    postgresql.ENUM(name="run_trigger").drop(op.get_bind(), checkfirst=True)
