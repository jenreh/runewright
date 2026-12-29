"""What the web server and the worker both need for the runs."""

from collections import Counter
from collections.abc import Iterable, Sequence

from runewright.evidence import Evidence
from runewright_documents import DocumentEntity, document_repo, record_repo
from runewright_runs.backend.models import Source
from sqlalchemy.ext.asyncio import AsyncSession


def _names(documents: Iterable[DocumentEntity]) -> dict[int, str]:
    """Return a name for each document that no other one has."""
    seen: Counter[str] = Counter()
    names = {}
    for document in documents:
        seen[document.name] += 1
        number = seen[document.name]
        names[document.id] = (
            f"{document.name} ({number})" if number > 1 else document.name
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
