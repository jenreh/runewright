"""The tables of the documents."""

from datetime import datetime
from typing import Any

from appkit_commons.database.entities import ArrayType, Base, Entity
from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from runewright_documents.backend.models import (
    LONGEST_NAME,
    LONGEST_SUBJECT,
    DocumentStatus,
)


class DocumentEntity(Entity, Base):
    """One uploaded file. Its content is in ``DocumentFiles``."""

    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("project_id", "hash"),)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(LONGEST_NAME))
    type: Mapped[str] = mapped_column(String(10))
    ending: Mapped[str] = mapped_column(String(5))
    size: Mapped[int] = mapped_column(BigInteger)
    hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(10), default=DocumentStatus.WAITING)
    taken_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    problem: Mapped[str] = mapped_column(String(20), default="")
    pages: Mapped[int] = mapped_column(default=0)
    languages: Mapped[list[str]] = mapped_column(ArrayType, default=list)
    page_kinds: Mapped[list[str]] = mapped_column(ArrayType, default=list)
    subject: Mapped[str] = mapped_column(String(LONGEST_SUBJECT), default="")
    is_subject_confirmed: Mapped[bool] = mapped_column(default=False)

    def to_dict(self) -> dict[str, Any]:
        """Return what a member may see of the document."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "size": self.size,
            "status": self.status,
            "problem": self.problem,
            "pages": self.pages,
            "languages": self.languages,
            "page_kinds": self.page_kinds,
            "subject": self.subject,
            "is_subject_confirmed": self.is_subject_confirmed,
        }


class RecordEntity(Entity, Base):
    """One passage, table or figure of a document, as the core returns it."""

    __tablename__ = "document_records"
    __table_args__ = (
        Index("ix_document_records_document_id_page", "document_id", "page"),
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE")
    )
    page: Mapped[int]
    record: Mapped[dict[str, Any]] = mapped_column(JSON)

    def to_dict(self) -> dict[str, Any]:
        """Return what the preview shows of the record."""
        return {
            "kind": self.record["kind"],
            "section": self.record["section"],
            "text": self.record["text"],
            "box": self.record["bbox"] or [],
        }
