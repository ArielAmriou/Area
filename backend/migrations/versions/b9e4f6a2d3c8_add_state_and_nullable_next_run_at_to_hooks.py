"""add state to hooks and make next_run_at nullable

Revision ID: b9e4f6a2d3c8
Revises: a8d3e5f1c2b7
Create Date: 2026-12-12 14:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b9e4f6a2d3c8"
down_revision: str | Sequence[str] | None = "a8d3e5f1c2b7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "hooks",
        sa.Column(
            "state",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    # NULL now means: the action will never run again.
    op.alter_column(
        "hooks",
        "next_run_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Before this migration, a finished hook was disabled instead.
    op.execute(
        "UPDATE hooks SET enable = false, next_run_at = now() WHERE next_run_at IS NULL"
    )
    op.alter_column(
        "hooks",
        "next_run_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=False,
    )
    op.drop_column("hooks", "state")
