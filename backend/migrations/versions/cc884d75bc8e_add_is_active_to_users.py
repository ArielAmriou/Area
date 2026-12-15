"""add is_active to users

Revision ID: cc884d75bc8e
Revises: c7600d0235ec
Create Date: 2026-12-05 11:23:14.117252

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "cc884d75bc8e"
down_revision: str | Sequence[str] | None = "c7600d0235ec"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "is_active")
