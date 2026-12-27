"""Read documents into evidence records, without a model."""

from runewright.reading.cutting import to_evidence
from runewright.reading.domain import (
    Block,
    Heading,
    Note,
    Paragraph,
    ReadingError,
    ReadResult,
    Table,
)
from runewright.reading.drawings import ROOM_PATTERN
from runewright.reading.pdf import PDF_LIBRARY, PdfLibrary
from runewright.reading.services import Parser, read_documents
from runewright.reading.tables import join_continued, profile
