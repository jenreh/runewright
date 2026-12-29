"""Projects and their members

Revision ID: b1f7c2a9d3e4
Revises:
Create Date: 2026-12-28 15:30:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from appkit_commons.database.entities import ArrayType

from alembic import op

revision: str = "b1f7c2a9d3e4"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _entity_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        *(
            sa.Column(
                name,
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            )
            for name in ("created", "updated")
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "projects",
        *_entity_columns(),
        sa.Column("slug", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("question", sa.String(500), nullable=False),
        sa.Column("languages", ArrayType(), nullable=False),
        sa.Column("profile", sa.String(10), nullable=False),
        sa.Column("customer_agreed", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_projects_id", "projects", ["id"])
    op.create_table(
        "project_members",
        *_entity_columns(),
        sa.Column(
            "project_id",
            sa.Integer(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(10), nullable=False),
        sa.Column("page", sa.String(20), nullable=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("project_id", "user_id"),
    )
    op.create_index("ix_project_members_id", "project_members", ["id"])
    op.create_index("ix_project_members_user_id", "project_members", ["user_id"])


def downgrade() -> None:
    op.drop_table("project_members")
    op.drop_table("projects")
