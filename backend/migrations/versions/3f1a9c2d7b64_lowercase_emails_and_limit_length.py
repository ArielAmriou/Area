"""lowercase emails and limit their length

Revision ID: 3f1a9c2d7b64
Revises: 18204cf8678d
Create Date: 2026-12-07 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3f1a9c2d7b64"
down_revision: str | Sequence[str] | None = "18204cf8678d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # The API now lowercases emails, so existing ones must be lowercase too,
    # or their owners could no longer log in. This fails (unique index) if two
    # accounts differ only by case, e.g. Alice@x.com and alice@x.com: delete
    # one of them first.
    op.execute("UPDATE users SET email = lower(email)")
    # The first migration created the column without a length; match the model.
    op.alter_column(
        "users",
        "email",
        type_=sa.String(length=320),
        existing_type=sa.String(),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    # The original case of the emails is lost and cannot be restored.
    op.alter_column(
        "users",
        "email",
        type_=sa.String(),
        existing_type=sa.String(length=320),
        existing_nullable=False,
    )
