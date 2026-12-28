"""Documents and what was found in them

Revision ID: d7a3f05e91bc
Revises: c4e8d1b7f2a6
Create Date: 2026-12-28 22:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from appkit_commons.database.entities import ArrayType

from alembic import op

revision: str = "d7a3f05e91bc"
down_revision: str | None = "c4e8d1b7f2a6"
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


def _parent(name: str, table: str) -> sa.Column:
    key = sa.ForeignKey(f"{table}.id", ondelete="CASCADE")
    return sa.Column(name, sa.Integer(), key, nullable=False)


def upgrade() -> None:
    op.create_table(
        "documents",
        *_entity_columns(),
        _parent("project_id", "projects"),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("ending", sa.String(5), nullable=False),
        sa.Column("size", sa.BigInteger(), nullable=False),
        sa.Column("hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("taken_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("problem", sa.String(20), nullable=False),
        sa.Column("pages", sa.Integer(), nullable=False),
        sa.Column("languages", ArrayType(), nullable=False),
        sa.Column("page_kinds", ArrayType(), nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("is_subject_confirmed", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("project_id", "hash"),
    )
    op.create_index("ix_documents_id", "documents", ["id"])
    op.create_table(
        "document_records",
        *_entity_columns(),
        _parent("document_id", "documents"),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("record", sa.JSON(), nullable=False),
    )
    op.create_index("ix_document_records_id", "document_records", ["id"])
    op.create_index(
        "ix_document_records_document_id_page",
        "document_records",
        ["document_id", "page"],
    )


def downgrade() -> None:
    op.drop_table("document_records")
    op.drop_table("documents")
