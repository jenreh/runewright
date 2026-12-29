"""Documents and what was found in them."""

from enum import StrEnum
from typing import Any, Final

from runewright.base import DomainModel

LONGEST_NAME: Final = 255
LONGEST_SUBJECT: Final = 200


class DocumentType(StrEnum):
    """The types that can be uploaded and previewed."""

    PDF = "pdf"
    WORD = "word"
    EXCEL = "excel"
    POWERPOINT = "powerpoint"
    CSV = "csv"
    HTML = "html"
    IMAGE = "image"


UNREAD_TYPES: Final = frozenset({DocumentType.POWERPOINT, DocumentType.IMAGE})
"""They are shown, but the core has no reader for them yet."""


class DocumentStatus(StrEnum):
    """How far a document is."""

    WAITING = "waiting"
    READING = "reading"
    READ = "read"
    FAILED = "failed"


class ReadingProblem(StrEnum):
    """Why a file could not be read."""

    DAMAGED = "damaged"
    TOO_SLOW = "too_slow"


class UploadProblem(StrEnum):
    """Why a file was not taken."""

    UNKNOWN_TYPE = "unknown_type"
    TOO_LARGE = "too_large"
    TOO_MANY = "too_many"
    ALREADY_HERE = "already_here"


class DocumentNotFoundError(Exception):
    """The project has no such document."""


class Document(DomainModel):
    """One document in the list."""

    id: int
    name: str
    type: DocumentType
    size: int
    status: DocumentStatus
    problem: str = ""
    pages: int = 0
    languages: list[str] = []
    page_kinds: list[str] = []
    """For each page one letter per record: p passage, t table, f figure."""

    subject: str = ""
    is_subject_confirmed: bool = False

    @property
    def is_open(self) -> bool:
        """Whether it still has to be read."""
        return self.status in {DocumentStatus.WAITING, DocumentStatus.READING}

    @property
    def empty_pages(self) -> int:
        """The number of pages without text. They can have a figure."""
        return sum(not kinds.strip("f") for kinds in self.page_kinds)

    @property
    def needs_check(self) -> bool:
        """Whether a person should look at it."""
        read = self.status == DocumentStatus.READ
        return self.status == DocumentStatus.FAILED or (read and self.empty_pages > 0)


class Record(DomainModel):
    """One passage, table or figure as it was read."""

    kind: str
    section: str
    text: str
    box: list[float] = []


class Outcome(DomainModel):
    """What became of one uploaded file."""

    name: str
    problem: UploadProblem | None = None


class Found(DomainModel):
    """What the reading program returns for one file."""

    pages: int
    records: list[dict[str, Any]] = []
