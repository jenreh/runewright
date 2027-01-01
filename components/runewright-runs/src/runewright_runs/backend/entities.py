"""The tables of the runs."""

from datetime import datetime
from typing import Any

from appkit_commons.database.entities import ArrayType, Base, Entity
from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from runewright_runs.backend.models import RunStatus

_IS_ACTIVE = text("ended_at IS NULL")


class RunEntity(Entity, Base):
    """One run. This table is also the queue of the workers."""

    __tablename__ = "runs"
    __table_args__ = (
        # Two people who start a run at the same time must not both get one.
        Index(
            "ix_runs_one_active",
            "project_id",
            unique=True,
            postgresql_where=_IS_ACTIVE,
            sqlite_where=_IS_ACTIVE,
        ),
        Index("ix_runs_project_id", "project_id"),
    )

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default=RunStatus.WAITING)
    wish: Mapped[str] = mapped_column(String(10), default="")
    reason: Mapped[str] = mapped_column(String(10), default="")
    problem: Mapped[str] = mapped_column(String(300), default="")
    # No foreign keys, as in the members of a project
    started_by: Mapped[int]
    halted_by: Mapped[int | None]
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    documents: Mapped[list[int]] = mapped_column(JSON)
    passes: Mapped[int] = mapped_column(default=1)
    goal: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str] = mapped_column(String(200))
    cost_limit: Mapped[float]

    worker: Mapped[str] = mapped_column(String(60), default="")
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    is_drafting: Mapped[bool] = mapped_column(default=False)
    done: Mapped[int] = mapped_column(default=0)
    total: Mapped[int] = mapped_column(default=0)
    failed: Mapped[int] = mapped_column(default=0)
    things: Mapped[int] = mapped_column(default=0)
    relations: Mapped[int] = mapped_column(default=0)
    spent: Mapped[float] = mapped_column(default=0)
    seconds: Mapped[float] = mapped_column(default=0)
    glimpse: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    version: Mapped[str] = mapped_column(String(40), default="")
    ontology: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    subjects: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    notes: Mapped[list[str]] = mapped_column(ArrayType, default=list)
    measures: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)

    def to_dict(self) -> dict[str, Any]:
        """Return what a member may see. The names of the people come later."""
        names = (
            "id kind status wish reason problem created ended_at model version goal"
            " passes documents is_drafting done total failed things relations spent"
            " cost_limit seconds glimpse measures notes"
        )
        drafted = self.ontology or {}
        return {
            **{name: getattr(self, name) for name in names.split()},
            "types_drafted": len(drafted.get("types", [])),
            "relations_drafted": len(drafted.get("relations", [])),
        }


class RunReadingEntity(Entity, Base):
    """What a run found in one passage. It is written once and never paid again."""

    __tablename__ = "run_readings"
    __table_args__ = (UniqueConstraint("run_id", "record"),)

    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    # No foreign key: this package does not know the one with the documents.
    document_id: Mapped[int] = mapped_column(index=True)
    record: Mapped[str] = mapped_column(String(300))
    reading: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    """Nothing if the model gave no valid answer."""
