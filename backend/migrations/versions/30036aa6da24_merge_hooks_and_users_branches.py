"""merge hooks and users branches

Revision ID: 30036aa6da24
Revises: 3f1a9c2d7b64, f1a2b3c4d5e6
Create Date: 2026-12-10 14:10:19.278389

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "30036aa6da24"
down_revision: str | Sequence[str] | None = ("3f1a9c2d7b64", "f1a2b3c4d5e6")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
