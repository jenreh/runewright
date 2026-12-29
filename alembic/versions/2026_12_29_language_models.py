"""The language models that an administrator sets up

Revision ID: b41d7c90e6f3
Revises: e8b2c6f4a017
Create Date: 2026-12-29 10:10:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from appkit_commons.database.entities import EncryptedString

from alembic import op

revision: str = "b41d7c90e6f3"
down_revision: str | None = "e8b2c6f4a017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "language_models",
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
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("model", sa.String(80), nullable=False),
        sa.Column("address", sa.String(100), nullable=False),
        sa.Column("resource", sa.String(64), nullable=False),
        sa.Column("project", sa.String(30), nullable=False),
        sa.Column("region", sa.String(30), nullable=False),
        sa.Column("api_key", EncryptedString(), nullable=True),
        sa.Column("input_price", sa.Double(), nullable=True),
        sa.Column("output_price", sa.Double(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint(
            "provider", "model", "address", "resource", "project", "region"
        ),
    )
    op.create_index("ix_language_models_id", "language_models", ["id"])


def downgrade() -> None:
    op.drop_table("language_models")
