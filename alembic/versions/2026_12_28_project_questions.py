"""A project begins with several questions

Revision ID: c4e8d1b7f2a6
Revises: b1f7c2a9d3e4
Create Date: 2026-12-28 19:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from appkit_commons.database.entities import ArrayType

from alembic import op

revision: str = "c4e8d1b7f2a6"
down_revision: str | None = "b1f7c2a9d3e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _copy(target: str, *, postgres: str, sqlite: str) -> None:
    """Fill a column in SQL, so that ``alembic upgrade --sql`` works too."""
    is_postgres = op.get_context().dialect.name == "postgresql"
    source = postgres if is_postgres else sqlite
    op.execute(f"UPDATE projects SET {target} = {source}")  # noqa: S608


def upgrade() -> None:
    op.add_column("projects", sa.Column("questions", ArrayType(), nullable=True))
    _copy("questions", postgres="ARRAY[question]", sqlite="json_array(question)")
    with op.batch_alter_table("projects") as table:
        table.alter_column("questions", existing_type=ArrayType(), nullable=False)
        table.drop_column("question")


def downgrade() -> None:
    """Keep only the first question, because the old column has space for one."""
    op.add_column("projects", sa.Column("question", sa.String(500), nullable=True))
    _copy("question", postgres="questions[1]", sqlite="json_extract(questions, '$[0]')")
    with op.batch_alter_table("projects") as table:
        table.alter_column("question", existing_type=sa.String(500), nullable=False)
        table.drop_column("questions")
