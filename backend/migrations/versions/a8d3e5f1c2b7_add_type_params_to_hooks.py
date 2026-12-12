"""add type, params and created_at to hooks

Revision ID: a8d3e5f1c2b7
Revises: 30036aa6da24
Create Date: 2026-12-12 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a8d3e5f1c2b7"
down_revision: str | Sequence[str] | None = "30036aa6da24"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Existing hooks become `timer.every` 1 minute, which is what the scheduler
    # did for every hook until now. The temporary defaults are then removed:
    # a new hook must give its type and params.
    op.add_column(
        "hooks",
        sa.Column(
            "type",
            sa.String(length=100),
            server_default="timer.every",
            nullable=False,
        ),
    )
    op.add_column(
        "hooks",
        sa.Column(
            "params",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("""'{"type": "minutes", "minutes": 1}'::jsonb"""),
            nullable=False,
        ),
    )
    op.alter_column("hooks", "type", server_default=None)
    op.alter_column("hooks", "params", server_default=None)
    op.add_column(
        "hooks",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("hooks", "created_at")
    op.drop_column("hooks", "params")
    op.drop_column("hooks", "type")
