"""link nodes with edges

Each node gets a `ref` (its id in the workflow, chosen by the client) and the
nodes are linked by a new `edges` table, so a workflow is a tree of nodes
instead of a list (ADR-0015). Every existing list becomes a chain:
trigger -> position 0 -> position 1 -> ...

Revision ID: d4e8b2f6a1c9
Revises: c3d7a9e1f4b2
Create Date: 2026-12-21 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4e8b2f6a1c9"
down_revision: str | Sequence[str] | None = "c3d7a9e1f4b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("nodes", sa.Column("ref", sa.String(length=64), nullable=True))
    op.execute("UPDATE nodes SET ref = 'n' || position")
    op.alter_column("nodes", "ref", nullable=False)

    op.create_table(
        "edges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("workflow_id", sa.Integer(), nullable=False),
        sa.Column("source_node_id", sa.Integer(), nullable=True),
        sa.Column("target_node_id", sa.Integer(), nullable=False),
        sa.Column("branch", sa.String(length=50), server_default="out", nullable=False),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflows.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("target_node_id"),
    )
    op.create_index(op.f("ix_edges_workflow_id"), "edges", ["workflow_id"])
    op.create_index(op.f("ix_edges_source_node_id"), "edges", ["source_node_id"])

    # Each node hangs from the node just before it, or from the trigger for the
    # first one. After a condition, from its `true` branch: a false condition
    # still stops the chain.
    op.execute(
        """
        INSERT INTO edges (workflow_id, source_node_id, target_node_id, branch)
        SELECT n.workflow_id, p.id, n.id,
               CASE WHEN p.type = 'logic.if' THEN 'true' ELSE 'out' END
        FROM nodes n
        LEFT JOIN nodes p
          ON p.workflow_id = n.workflow_id AND p.position = n.position - 1
        """
    )

    op.drop_constraint("uq_nodes_workflow_id_position", "nodes", type_="unique")
    op.drop_column("nodes", "position")
    op.create_unique_constraint(
        "uq_nodes_workflow_id_ref", "nodes", ["workflow_id", "ref"]
    )


def downgrade() -> None:
    """Downgrade schema.

    The tree is flattened back into a list: nodes closer to the trigger come
    first, then by id. Branches are lost.
    """
    op.drop_constraint("uq_nodes_workflow_id_ref", "nodes", type_="unique")
    op.add_column("nodes", sa.Column("position", sa.Integer(), nullable=True))
    op.execute(
        """
        WITH RECURSIVE walk (id, depth) AS (
            SELECT target_node_id, 0 FROM edges WHERE source_node_id IS NULL
            UNION ALL
            SELECT e.target_node_id, w.depth + 1
            FROM edges e JOIN walk w ON e.source_node_id = w.id
        ),
        ordered AS (
            SELECT n.id,
                   ROW_NUMBER() OVER (
                       PARTITION BY n.workflow_id
                       ORDER BY COALESCE(w.depth, 2147483647), n.id
                   ) - 1 AS position
            FROM nodes n LEFT JOIN walk w ON w.id = n.id
        )
        UPDATE nodes SET position = ordered.position
        FROM ordered WHERE nodes.id = ordered.id
        """
    )
    op.alter_column("nodes", "position", nullable=False)
    op.create_unique_constraint(
        "uq_nodes_workflow_id_position", "nodes", ["workflow_id", "position"]
    )

    op.drop_index(op.f("ix_edges_source_node_id"), table_name="edges")
    op.drop_index(op.f("ix_edges_workflow_id"), table_name="edges")
    op.drop_table("edges")
    op.drop_column("nodes", "ref")
