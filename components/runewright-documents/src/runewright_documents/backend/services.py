"""What a person can do with the documents of a project."""

import asyncio
from collections.abc import AsyncIterable, AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePath
from typing import Final, NamedTuple, Protocol

from appkit_commons.database.session import get_asyncdb_session
from runewright_projects import Role, Sessions, require_role
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_documents.backend.entities import DocumentEntity, RecordEntity
from runewright_documents.backend.files import DocumentFiles, IncomingFile
from runewright_documents.backend.filetype import MEDIA_TYPES, ending, file_type
from runewright_documents.backend.language import languages_of
from runewright_documents.backend.models import (
    LONGEST_NAME,
    LONGEST_SUBJECT,
    Document,
    DocumentNotFoundError,
    DocumentStatus,
    DocumentType,
    Found,
    Outcome,
    Record,
    UploadProblem,
)
from runewright_documents.backend.reader import (
    LONGEST_READING,
    ReadingFailedError,
    read_file,
)
from runewright_documents.backend.repository import document_repo, record_repo

_GIVEN_UP: Final = timedelta(seconds=2 * LONGEST_READING)
"""A document that is read for longer was interrupted."""

_LETTERS: Final = {
    "table": "t",
    "parts_list": "t",
    "room_label": "t",
    "title_block": "t",
    "figure": "f",
}


class Chunk(Protocol):
    """A part of an uploaded file. The first part of each file has the offset 0."""

    @property
    def filename(self) -> str: ...
    @property
    def offset(self) -> int: ...
    @property
    def data(self) -> bytes: ...


class StoredFile(NamedTuple):
    """A file as it was uploaded."""

    path: Path
    name: str
    media_type: str


async def _nothing(_: AsyncSession, __: int) -> None:
    """Nobody else keeps something about a document."""


class DocumentService:
    """Documents, their files and what was found in them.

    Each method gets the signed-in person and the address of the project first, and
    checks the role itself. It raises ``ProjectNotFoundError`` if the role is missing
    and ``DocumentNotFoundError`` if the document belongs to another project.
    """

    def __init__(
        self,
        files: DocumentFiles,
        session: Sessions = get_asyncdb_session,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        read: Callable[[Path], Awaitable[Found]] = read_file,
        max_files: int = 500,
        *,
        before_delete: Callable[[AsyncSession, int], Awaitable[None]] = _nothing,
    ) -> None:
        """Connect the service.

        A project can have *max_files* documents. *before_delete* removes what others
        keep about the document with this id.
        """
        self._files = files
        self._session = session
        self._clock = clock
        self._read = read
        self._max_files = max_files
        self._before_delete = before_delete
        self._reading = asyncio.Lock()

    @property
    def max_bytes(self) -> int:
        """The size of the largest file that a person can upload."""
        return self._files.max_bytes

    async def all(self, user_id: int, slug: str) -> list[Document]:
        """Return all documents of a project."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug)
            found = await document_repo.find_by_project(session, project.id)
            return [Document(**document.to_dict()) for document in found]

    async def may_edit(self, user_id: int, slug: str) -> bool:
        """Return whether the person may add, correct and delete documents."""
        async with self._session() as session:
            _, member = await require_role(session, user_id, slug)
            return Role(member.role).covers(Role.EDITOR)

    async def records(
        self, user_id: int, slug: str, document_id: int, page: int
    ) -> list[Record]:
        """Return what was found on a page."""
        async with self._session() as session:
            document = await _open(session, user_id, slug, document_id)
            found = await record_repo.find_by_page(session, document.id, page)
            return [Record(**record.to_dict()) for record in found]

    async def file(self, user_id: int, slug: str, document_id: int) -> StoredFile:
        """Return the file of a document."""
        async with self._session() as session:
            document = await _open(session, user_id, slug, document_id)
            media_type = MEDIA_TYPES[document.ending]
            return StoredFile(self._place(document), document.name, media_type)

    async def upload(
        self, user_id: int, slug: str, chunks: AsyncIterable[Chunk]
    ) -> AsyncIterator[Outcome]:
        """Take files and tell for each one what became of it. Only for editors."""
        async with self._session() as session:
            await require_role(session, user_id, slug, Role.EDITOR)
        parts = aiter(chunks)
        chunk = await anext(parts, None)
        while chunk:
            name = PurePath(chunk.filename).name[-LONGEST_NAME:]
            with self._files.receive() as incoming:
                incoming.write(chunk.data)
                while (chunk := await anext(parts, None)) and chunk.offset:
                    incoming.write(chunk.data)
                incoming.finish()
                problem = await self._take(user_id, slug, name, incoming)
            yield Outcome(name=name, problem=problem)

    async def set_subject(
        self, user_id: int, slug: str, document_id: int, subject: str
    ) -> None:
        """Say what a document is about. Only for editors."""
        async with self._session() as session:
            document = await _open(session, user_id, slug, document_id, Role.EDITOR)
            document.subject = subject.strip()[:LONGEST_SUBJECT]
            document.is_subject_confirmed = True

    async def read_again(self, user_id: int, slug: str, document_id: int) -> None:
        """Let a document wait to be read once more. Only for editors.

        What was found in it stays until there is something new.
        """
        async with self._session() as session:
            document = await _open(session, user_id, slug, document_id, Role.EDITOR)
            await document_repo.let_wait(session, document.id)

    async def delete(self, user_id: int, slug: str, document_id: int) -> int:
        """Delete a document and return how many records it had. Only for editors."""
        async with self._session() as session:
            document = await _open(session, user_id, slug, document_id, Role.EDITOR)
            count = await record_repo.count_by_document(session, document.id)
            await self._before_delete(session, document.id)
            await record_repo.delete_by_document(session, document.id)
            await document_repo.delete(session, document)
            self._files.delete(document.project_id, document.hash, document.ending)
        return count

    async def read_next(self, user_id: int, slug: str) -> bool:
        """Read one document that waits. Return whether there was one.

        A server reads one document after the other, so that it can still answer.
        """
        async with self._reading:
            async with self._session() as session:
                project, _ = await require_role(session, user_id, slug)
                now = self._clock()
                document = await document_repo.find_next_to_read(
                    session, project.id, now - _GIVEN_UP
                )
                if document is None:
                    return False
                document.status, document.taken_at = DocumentStatus.READING, now
            try:
                found = await self._read(self._place(document))
            except ReadingFailedError as error:
                await self._note_failure(document.id, error)
            else:
                await self._note_records(document.id, found)
        return True

    def _place(self, document: DocumentEntity) -> Path:
        return self._files.find(document.project_id, document.hash, document.ending)

    async def _take(
        self, user_id: int, slug: str, name: str, incoming: IncomingFile
    ) -> UploadProblem | None:
        """Add an uploaded file to the project, or return why not."""
        if incoming.is_too_large:
            return UploadProblem.TOO_LARGE
        type_ = await asyncio.to_thread(file_type, incoming.path, name)
        if type_ is None:
            return UploadProblem.UNKNOWN_TYPE
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.EDITOR)
            hashes = await document_repo.find_hashes(session, project.id)
            if incoming.hash in hashes:
                return UploadProblem.ALREADY_HERE
            if len(hashes) >= self._max_files:
                return UploadProblem.TOO_MANY
            await document_repo.create(
                session,
                DocumentEntity(
                    project_id=project.id,
                    name=name,
                    type=type_,
                    ending=ending(name),
                    size=incoming.size,
                    hash=incoming.hash,
                ),
            )
            self._files.keep(incoming, project.id, ending(name))
        return None

    async def _note_failure(self, document_id: int, error: ReadingFailedError) -> None:
        async with self._session() as session:
            if document := await document_repo.find_by_id(session, document_id):
                document.status = DocumentStatus.FAILED
                document.problem = error.problem

    async def _note_records(self, document_id: int, found: Found) -> None:
        async with self._session() as session:
            document = await document_repo.find_by_id(session, document_id)
            if document is None:
                return  # It was deleted in the meantime.
            # A format without pages, such as Word, has everything on its first one.
            records = [(record["page"] or 1, record) for record in found.records]
            kinds = [""] * found.pages
            for page, record in records:
                kinds[page - 1] += _LETTERS.get(record["kind"], "p")
            await record_repo.delete_by_document(session, document.id)
            session.add_all(
                RecordEntity(document_id=document.id, page=page, record=record)
                for page, record in records
            )
            document.status, document.problem = DocumentStatus.READ, ""
            document.pages = found.pages
            document.page_kinds = kinds
            document.languages = languages_of(
                " ".join(record["text"] for _, record in records)
            )
            if not document.is_subject_confirmed:
                document.subject = _suggest_subject(document, found)


async def _open(
    session: AsyncSession,
    user_id: int,
    slug: str,
    document_id: int,
    needed: Role = Role.READER,
) -> DocumentEntity:
    """Return a document of the project, if the person has the role."""
    project, _ = await require_role(session, user_id, slug, needed)
    document = await document_repo.find_in_project(session, project.id, document_id)
    if document is None:
        raise DocumentNotFoundError
    return document


def _suggest_subject(document: DocumentEntity, found: Found) -> str:
    """Return the first heading, or the name of the file without its ending."""
    # The headings of a spreadsheet are the names of its sheets.
    if document.type != DocumentType.EXCEL:
        for record in found.records:
            if heading := record["section"].partition(" > ")[0]:
                return heading[:LONGEST_SUBJECT]
    words = PurePath(document.name).stem.replace("_", " ").replace("-", " ").split()
    return " ".join(words)[:LONGEST_SUBJECT]
