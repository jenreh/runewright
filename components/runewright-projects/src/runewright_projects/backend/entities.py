"""The tables of the projects."""

from datetime import datetime
from typing import Any

from appkit_commons.database.entities import ArrayType, Base, Entity
from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column


class ProjectEntity(Entity, Base):
    """One project."""

    __tablename__ = "projects"

    slug: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    questions: Mapped[list[str]] = mapped_column(ArrayType)
    languages: Mapped[list[str]] = mapped_column(ArrayType)
    profile: Mapped[str] = mapped_column(String(10))
    customer_agreed: Mapped[bool]

    def to_dict(self) -> dict[str, Any]:
        """Return what a member may see of the project."""
        return {
            "slug": self.slug,
            "name": self.name,
            "questions": self.questions,
            "languages": self.languages,
            "profile": self.profile,
        }


class MemberEntity(Entity, Base):
    """A person in a project, and the page that they had open last."""

    __tablename__ = "project_members"
    __table_args__ = (UniqueConstraint("project_id", "user_id"),)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    # No foreign key: appkit-auth creates its tables when the app starts, which is
    # later than the migrations.
    user_id: Mapped[int] = mapped_column(index=True)
    role: Mapped[str] = mapped_column(String(10))
    page: Mapped[str | None] = mapped_column(String(20))
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
