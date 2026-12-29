"""Runs and what they found in each passage

Revision ID: e8b2c6f4a017
Revises: d7a3f05e91bc
Create Date: 2026-12-28 23:50:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from appkit_commons.database.entities import ArrayType

from alembic import op

revision: str = "e8b2c6f4a017"
down_revision: str | None = "d7a3f05e91bc"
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
        "runs",
        *_entity_columns(),
        _parent("project_id", "projects"),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("wish", sa.String(10), nullable=False),
        sa.Column("reason", sa.String(10), nullable=False),
        sa.Column("problem", sa.String(300), nullable=False),
        sa.Column("started_by", sa.Integer(), nullable=False),
        sa.Column("halted_by", sa.Integer(), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("documents", sa.JSON(), nullable=False),
        sa.Column("passes", sa.Integer(), nullable=False),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("model", sa.String(200), nullable=False),
        sa.Column("cost_limit", sa.Double(), nullable=False),
        sa.Column("worker", sa.String(60), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_drafting", sa.Boolean(), nullable=False),
        sa.Column("done", sa.Integer(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),
        sa.Column("things", sa.Integer(), nullable=False),
        sa.Column("relations", sa.Integer(), nullable=False),
        sa.Column("spent", sa.Double(), nullable=False),
        sa.Column("seconds", sa.Double(), nullable=False),
        sa.Column("glimpse", sa.JSON(), nullable=True),
        sa.Column("version", sa.String(40), nullable=False),
        sa.Column("ontology", sa.JSON(), nullable=True),
        sa.Column("subjects", sa.JSON(), nullable=False),
        sa.Column("notes", ArrayType(), nullable=False),
        sa.Column("measures", sa.JSON(), nullable=False),
    )
    op.create_index("ix_runs_id", "runs", ["id"])
    op.create_index("ix_runs_project_id", "runs", ["project_id"])
    # A project has one active run at most.
    is_active = sa.text("ended_at IS NULL")
    op.create_index(
        "ix_runs_one_active",
        "runs",
        ["project_id"],
        unique=True,
        postgresql_where=is_active,
        sqlite_where=is_active,
    )
    op.create_table(
        "run_readings",
        *_entity_columns(),
        _parent("run_id", "runs"),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("record", sa.String(300), nullable=False),
        sa.Column("reading", sa.JSON(), nullable=True),
        sa.UniqueConstraint("run_id", "record"),
    )
    op.create_index("ix_run_readings_id", "run_readings", ["id"])
    op.create_index("ix_run_readings_document_id", "run_readings", ["document_id"])


def downgrade() -> None:
    op.drop_table("run_readings")
    op.drop_table("runs")
