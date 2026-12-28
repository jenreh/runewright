"""The database, the people and the session of the tests, and the documents."""

from pathlib import Path

import pytest
from appkit_commons.registry import service_registry
from runewright_documents import DocumentFiles, DocumentService
from runewright_documents.backend import reading_program
from runewright_documents.backend.models import Found, ReadingProblem
from runewright_documents.backend.reader import ReadingFailedError
from runewright_projects import Sessions

from tests.support.projects import (  # noqa: F401
    Clock,
    clock,
    database,
    new_project,
    projects,
    signed_in,
    slug,
    users,
)


async def read_here(path: Path) -> Found:
    """Read without a process of its own, which ``test_reader.py`` tests."""
    try:
        return Found.model_validate(reading_program.read(path))
    except ValueError:
        raise ReadingFailedError(ReadingProblem.DAMAGED) from None


@pytest.fixture
def files(tmp_path: Path) -> DocumentFiles:
    return DocumentFiles(tmp_path / "kept", max_bytes=50_000)


@pytest.fixture
def documents(
    database: Sessions,  # noqa: F811
    files: DocumentFiles,
    clock: Clock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> DocumentService:
    service = DocumentService(
        files, session=database, clock=clock, read=read_here, max_files=10
    )
    registered = service_registry()._instances  # noqa: SLF001
    monkeypatch.setitem(registered, DocumentService, service)
    return service
