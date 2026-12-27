"""What a reader finds in a file, before it is cut into records."""

from pydantic import Field

from runewright.base import DomainModel
from runewright.evidence import Evidence


class ReadingError(Exception):
    """A path cannot be read."""


class Heading(DomainModel):
    level: int
    text: str
    page: int | None = None


class Paragraph(DomainModel):
    text: str
    page: int | None = None


class Note(DomainModel):
    """A header or footer. It often holds the name of the product."""

    text: str
    page: int | None = None


class Table(DomainModel):
    rows: list[list[str]]
    page: int | None = None
    caption: str = ""
    # Set for CSV files and spreadsheets, which runic can read again.
    sheet: str | None = None
    delimiter: str | None = None
    first_row: int | None = None  # of the file, counted from 1


type Block = Heading | Paragraph | Note | Table


class DocumentSummary(DomainModel):
    document_id: str
    passages: int
    tables: int


class ReadResult(DomainModel):
    records: list[Evidence] = Field(default_factory=list)
    documents: list[DocumentSummary] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)  # files that were not read
