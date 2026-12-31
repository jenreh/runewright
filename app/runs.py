"""What the web server and the worker both need for the runs."""

from collections import Counter
from collections.abc import Iterable, Sequence
from itertools import chain, count

from runewright.evidence import Evidence
from runewright_documents import DocumentEntity, document_repo, record_repo
from runewright_runs.backend.models import Source
from sqlalchemy.ext.asyncio import AsyncSession


def _names(documents: Iterable[DocumentEntity]) -> dict[int, str]:
    """Return a name for each document that no other one has."""
    documents = list(documents)
    # A file can really be called "manual (2)".
    real = {document.name for document in documents}
    names: dict[int, str] = {}
    for document in documents:
        numbered = (f"{document.name} ({number})" for number in count(2))
        free = (name for name in numbered if name not in real)
        names[document.id] = next(
            name for name in chain([document.name], free) if name not in names.values()
        )
    return names


class ProjectDocuments:
    """The documents of the projects for ``runewright_runs``, which doesn't know them."""

    async def find(self, session: AsyncSession, project_id: int) -> list[Source]:
        """Return all documents of a project."""
        documents = await document_repo.find_by_project(session, project_id)
        names = _names(documents)

        def source(document: DocumentEntity) -> Source:
            letters = Counter("".join(document.page_kinds))
            return Source(
                id=document.id,
                name=names[document.id],
                subject=document.subject,
                is_subject_confirmed=document.is_subject_confirmed,
                language=document.languages[0] if len(document.languages) == 1 else "",
                is_open=document.status in {"waiting", "reading"},
                pages=document.pages,
                passages=letters["p"],
                tables=letters["t"],
                figures=letters["f"],
            )

        return [source(document) for document in documents]

    async def count_characters(
        self, session: AsyncSession, project_id: int
    ) -> dict[int, int]:
        """Return the length of all passages for each document."""
        return await record_repo.count_characters(session, project_id)

    async def evidence(
        self, session: AsyncSession, project_id: int, documents: Sequence[int]
    ) -> list[Evidence]:
        """Return the records of these documents, with the name of their document."""
        found = await document_repo.find_by_project(session, project_id)
        return [
            Evidence.model_validate(row.record).model_copy(update={"document_id": name})
            for id_, name in _names(found).items()
            if id_ in documents
            for row in await record_repo.find_by_document(session, id_)
        ]
