"""Queries for documents and their records."""

from collections.abc import Iterable, Sequence
from datetime import datetime

from appkit_commons.database.base_repository import BaseRepository
from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_documents.backend.entities import DocumentEntity, RecordEntity
from runewright_documents.backend.models import DocumentStatus


class DocumentRepository(BaseRepository[DocumentEntity, AsyncSession]):
    """The documents of a project."""

    @property
    def model_class(self) -> type[DocumentEntity]:
        return DocumentEntity

    async def find_by_project(
        self, session: AsyncSession, project_id: int
    ) -> Sequence[DocumentEntity]:
        """Return the documents in the order in which they were uploaded."""
        query = (
            select(DocumentEntity)
            .where(DocumentEntity.project_id == project_id)
            .order_by(DocumentEntity.id)
        )
        return (await session.scalars(query)).all()

    async def find_in_project(
        self, session: AsyncSession, project_id: int, document_id: int
    ) -> DocumentEntity | None:
        """Return a document only if it belongs to this project."""
        return await session.scalar(
            select(DocumentEntity).where(
                DocumentEntity.project_id == project_id,
                DocumentEntity.id == document_id,
            )
        )

    async def find_hashes(self, session: AsyncSession, project_id: int) -> set[str]:
        """Return the hashes of all files of a project."""
        query = select(DocumentEntity.hash).where(
            DocumentEntity.project_id == project_id
        )
        return set(await session.scalars(query))

    async def count_by_project(
        self, session: AsyncSession, project_ids: Iterable[int]
    ) -> dict[int, tuple[int, int]]:
        """Return the number of documents and of their pages for each project."""
        query = (
            select(
                DocumentEntity.project_id,
                func.count(),
                func.coalesce(func.sum(DocumentEntity.pages), 0),
            )
            .where(DocumentEntity.project_id.in_(project_ids))
            .group_by(DocumentEntity.project_id)
        )
        return {row[0]: (row[1], row[2]) for row in await session.execute(query)}

    async def find_next_to_read(
        self, session: AsyncSession, project_id: int, given_up_before: datetime
    ) -> DocumentEntity | None:
        """Return a document that nobody reads.

        A document that was taken before *given_up_before* counts as one, because the
        server has stopped while it read. Two servers never get the same document.
        """
        interrupted = and_(
            DocumentEntity.status == DocumentStatus.READING,
            DocumentEntity.taken_at < given_up_before,
        )
        query = (
            select(DocumentEntity)
            .where(DocumentEntity.project_id == project_id)
            .where(or_(DocumentEntity.status == DocumentStatus.WAITING, interrupted))
            .order_by(DocumentEntity.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        return await session.scalar(query)

    async def let_wait(self, session: AsyncSession, document_id: int) -> None:
        """Let a document wait again, unless it waits or somebody reads it."""
        done = (DocumentStatus.READ, DocumentStatus.FAILED)
        await session.execute(
            update(DocumentEntity)
            .where(DocumentEntity.id == document_id, DocumentEntity.status.in_(done))
            .values(status=DocumentStatus.WAITING)
        )


class RecordRepository(BaseRepository[RecordEntity, AsyncSession]):
    """What was found in the documents."""

    @property
    def model_class(self) -> type[RecordEntity]:
        return RecordEntity

    async def find_by_page(
        self, session: AsyncSession, document_id: int, page: int
    ) -> Sequence[RecordEntity]:
        """Return the records of a page in the order of the document."""
        query = (
            select(RecordEntity)
            .where(RecordEntity.document_id == document_id, RecordEntity.page == page)
            .order_by(RecordEntity.id)
        )
        return (await session.scalars(query)).all()

    async def find_by_document(
        self, session: AsyncSession, document_id: int
    ) -> Sequence[RecordEntity]:
        """Return all records of a document in their order."""
        query = (
            select(RecordEntity)
            .where(RecordEntity.document_id == document_id)
            .order_by(RecordEntity.id)
        )
        return (await session.scalars(query)).all()

    async def count_characters(
        self, session: AsyncSession, project_id: int
    ) -> dict[int, int]:
        """Return the length of all passages for each document of a project."""
        record = RecordEntity.record
        query = (
            select(
                RecordEntity.document_id,
                func.sum(func.length(record["text"].as_string())),
            )
            .join(DocumentEntity, DocumentEntity.id == RecordEntity.document_id)
            .where(
                DocumentEntity.project_id == project_id,
                record["kind"].as_string() == "prose",
            )
            .group_by(RecordEntity.document_id)
        )
        return {row[0]: row[1] for row in await session.execute(query)}

    async def count_by_document(self, session: AsyncSession, document_id: int) -> int:
        """Return how many records a document has."""
        query = select(func.count()).where(RecordEntity.document_id == document_id)
        return await session.scalar(query) or 0

    async def delete_by_document(self, session: AsyncSession, document_id: int) -> None:
        """Delete all records of a document."""
        await session.execute(
            delete(RecordEntity).where(RecordEntity.document_id == document_id)
        )


document_repo = DocumentRepository()
record_repo = RecordRepository()
