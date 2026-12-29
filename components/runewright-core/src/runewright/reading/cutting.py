"""Cut the blocks of a document into evidence records along its headings."""

import hashlib
import re

from runewright.evidence import Evidence, EvidenceKind
from runewright.reading.domain import (
    Block,
    Box,
    Figure,
    Heading,
    Note,
    Paragraph,
    Table,
    TitleBlock,
)
from runewright.reading.tables import join_continued, profile

# Part of every id. Raise it when the readers or the cutting change.
READER = "runewright-reader/1"
CHUNK_SIZE = 1200
SHOWN_ROWS = 9  # of a table, the model sees the header and these rows


def _split(text: str, size: int) -> list[str]:
    """Cut *text* into parts of at most *size*, at a sentence end if there is one."""
    parts = []
    while len(text) > size:
        head = text[: size + 1]
        ends = [m.end() for m in re.finditer(r"[.!?]\s", head)]
        cut = ends[-1] if ends else head.rfind(" ")
        cut = cut if cut > 0 else size
        parts.append(text[:cut].strip())
        text = text[cut:].strip()
    return [*parts, text] if text else parts


class _Records:
    def __init__(
        self, document_id: str, chunk_size: int, file: str, source_hash: str
    ) -> None:
        self.document_id = document_id
        self.source_hash = source_hash
        self.file = file
        self.size = chunk_size
        self.records: list[Evidence] = []
        self.headings: list[Heading] = []
        self.pending: list[str] = []
        self.figures: list[Figure] = []  # in the pending passage
        self.page: int | None = None
        self.seen: dict[str, int] = {}

    @property
    def section(self) -> str:
        return " > ".join(h.text for h in self.headings)

    def add(
        self,
        kind: EvidenceKind,
        text: str,
        page: int | None,
        data: dict,
        bbox: Box | None = None,
    ) -> None:
        parts = [READER, self.document_id, kind, self.section, str(page), text]
        key = "\0".join(parts)
        number = self.seen[key] = self.seen.get(key, 0) + 1
        digest = hashlib.sha256(f"{key}\0{number}".encode()).hexdigest()[:16]
        self.records.append(
            Evidence(
                id=digest,
                document_id=self.document_id,
                page=page,
                bbox=bbox,
                kind=kind,
                section=self.section,
                text=text,
                data=data,
                reader=READER,
                source_hash=self.source_hash,
            )
        )

    def flush(self) -> None:
        if self.pending:
            self.add("prose", "\n".join(self.pending), self.page, {})
            self.pending = []
        for figure in self.figures:
            self.add("figure", figure.text, figure.page, {}, figure.bbox)
        self.figures = []

    def figure(self, block: Figure) -> None:
        """Add a figure after the passage in which it stands. It cuts no passage."""
        self.figures.append(block)
        if not self.pending:
            self.flush()

    def paragraph(self, block: Paragraph) -> None:
        for part in _split(block.text.strip(), self.size):
            full = len("\n".join([*self.pending, part])) > self.size
            if full or block.page != self.page:
                self.flush()
            if not self.pending:
                self.page = block.page
            self.pending.append(part)

    def table(self, block: Table) -> None:
        found = profile(block.rows, block.caption)
        lines = [f"Table: {found.caption}"] if found.caption else []
        lines += [" | ".join(r) for r in [found.header, *found.rows[:SHOWN_ROWS]]]
        if len(found.rows) > SHOWN_ROWS:
            lines.append(f"({len(found.rows)} rows in all)")
        data = found.model_dump(exclude={"titles", "headed"})
        if len(block.pages) > 1:
            data["pages"] = block.pages
        if self.file and block.first_row and found.headed:
            data |= {
                "file": self.file,
                "sheet": block.sheet,
                "delimiter": block.delimiter,
                "header_row": block.first_row + found.titles,
            }
        self.add(block.kind, "\n".join(lines), block.page, data, block.bbox)


def to_evidence(
    document_id: str,
    blocks: list[Block],
    *,
    chunk_size: int = CHUNK_SIZE,
    file: str = "",
    source_hash: str = "",
) -> list[Evidence]:
    """Return the records of one document, in the order of the document."""
    out = _Records(document_id, chunk_size, file, source_hash)
    for block in join_continued(blocks):
        match block:
            case Heading():
                out.flush()
                out.headings = [h for h in out.headings if h.level < block.level]
                out.headings.append(block)
            case Paragraph():
                out.paragraph(block)
            case Figure():
                out.figure(block)
            case Note():
                out.flush()
                out.add("note", block.text, block.page, {})
            case TitleBlock():
                out.flush()
                text = "; ".join(f"{k}: {v}" for k, v in block.fields.items())
                fields = {k: {"value": v} for k, v in block.fields.items()}
                out.add(
                    "title_block",
                    f"Title block: {text}",
                    block.page,
                    {"fields": fields},
                )
            case Table() if any(c.strip() for r in block.rows for c in r):
                out.flush()
                out.table(block)
    out.flush()
    return out.records
