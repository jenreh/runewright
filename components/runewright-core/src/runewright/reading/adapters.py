"""One reader for each kind of file. Every file is untrusted input."""

import csv
import re
import zipfile
from collections.abc import Callable
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

import docx
import openpyxl
import pypdfium2
from docx.table import Table as WordTable

from runewright.reading.docling import (
    docling_document,
    document_blocks,
    outline_of,
)
from runewright.reading.domain import Block, Heading, Note, Paragraph, Table
from runewright.reading.drawings import ROOM_PATTERN, drawing_blocks
from runewright.reading.pdf import PDF_LIBRARY, PdfLibrary, drawing_pages

# A Word or Excel file is a zip archive, so a small file can unpack to very much.
MAX_UNPACKED = 200_000_000

type Found = tuple[list[Block], list[str]]  # blocks and warnings


def _check_size(path: Path) -> None:
    with zipfile.ZipFile(path) as archive:
        if sum(i.file_size for i in archive.infolist()) > MAX_UNPACKED:
            raise ValueError(f"it unpacks to more than {MAX_UNPACKED} bytes")


def _decode(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")  # what Excel writes on Windows


# ── Text, Markdown and CSV ─────────────────────────────────────────────────


def _markdown_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def read_text(path: Path) -> Found:
    """Read plain text or Markdown: headings, pipe tables and paragraphs."""
    blocks: list[Block] = []
    lines: list[str] = []
    rows: list[list[str]] = []

    def close() -> None:
        if lines:
            blocks.append(Paragraph(text=" ".join(lines)))
            lines.clear()
        if rows:
            blocks.append(Table(rows=list(rows)))
            rows.clear()

    for line in _decode(path).splitlines():
        text = line.strip()
        if heading := re.match(r"(#{1,6})\s+(.*)", text):
            close()
            blocks.append(Heading(level=len(heading[1]), text=heading[2]))
        elif text.startswith("|"):
            if lines:
                close()
            if not re.fullmatch(r"[|\s:-]+", text):  # the line under the header
                rows.append(_markdown_row(text))
        elif text:
            if rows:
                close()
            lines.append(text)
        else:
            close()
    close()
    return blocks, []


def read_csv(path: Path) -> Found:
    text = _decode(path)
    try:
        dialect = csv.Sniffer().sniff(text[:10_000], delimiters=";,\t|")
    except csv.Error:
        dialect = csv.excel  # a single column has no delimiter
    lines = list(csv.reader(text.splitlines(), dialect))
    rows = [r for r in lines if any(r)]
    if not rows:
        return [], []
    table = Table(
        rows=rows, delimiter=dialect.delimiter, first_row=lines.index(rows[0]) + 1
    )
    return [table], []


# ── HTML ───────────────────────────────────────────────────────────────────


class _Html(HTMLParser):
    _BLOCKS = frozenset(
        ["p", "li", "div", "section", "article", "br", "caption", "pre", "blockquote"]
    )
    _SKIPPED = frozenset({"script", "style", "template"})

    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[Block] = []
        self.text: list[str] = []
        self.skipped = 0
        self.tables: list[list[list[tuple[str, int, int]]]] = []  # open tables
        self.cell: tuple[int, int] | None = None  # colspan and rowspan

    def take(self) -> str:
        text = " ".join("".join(self.text).split())
        self.text = []
        return text

    def close_paragraph(self) -> None:
        if not self.tables and (text := self.take()):
            self.blocks.append(Paragraph(text=text))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._SKIPPED:
            self.skipped += 1
        elif tag == "table":
            self.close_paragraph()
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in {"td", "th"} and self.tables and self.tables[-1]:
            spans = dict(attrs)
            self.cell = (_span(spans.get("colspan")), _span(spans.get("rowspan")))
            self.text = []
        elif tag in self._BLOCKS or re.fullmatch(r"h[1-6]", tag):
            self.close_paragraph()

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIPPED:
            self.skipped = max(0, self.skipped - 1)
        elif tag in {"td", "th"} and self.cell:
            self.tables[-1][-1].append((self.take(), *self.cell))
            self.cell = None
        elif tag == "table" and self.tables:
            if rows := _spread(self.tables.pop()):
                self.blocks.append(Table(rows=rows))
            self.text = []
        elif re.fullmatch(r"h[1-6]", tag) and not self.tables:
            if text := self.take():
                self.blocks.append(Heading(level=int(tag[1]), text=text))
        elif tag in self._BLOCKS:
            self.close_paragraph()

    def handle_data(self, data: str) -> None:
        if not self.skipped:
            self.text.append(data)


def _span(value: str | None) -> int:
    """Return how many places a cell covers, with a limit for a hostile page."""
    return min(int(value), 1000) if value and value.isdecimal() else 1


def _spread(rows: list[list[tuple[str, int, int]]]) -> list[list[str]]:
    """Repeat the text of a merged cell in every place that it covers."""
    grid: dict[tuple[int, int], str] = {}
    for y, row in enumerate(rows):
        x = 0
        for text, width, height in row:
            while (y, x) in grid:
                x += 1
            for dy in range(min(height, len(rows) - y)):
                for dx in range(width):
                    grid[(y + dy, x + dx)] = text
            x += width
    columns = max((x for _, x in grid), default=-1) + 1
    return [[grid.get((y, x), "") for x in range(columns)] for y in range(len(rows))]


def read_html(path: Path) -> Found:
    parser = _Html()
    parser.feed(_decode(path))
    parser.close()
    parser.close_paragraph()
    return parser.blocks, []


# ── Word and Excel ─────────────────────────────────────────────────────────


def read_word(path: Path) -> Found:
    _check_size(path)
    document = docx.Document(str(path))
    blocks: list[Block] = []
    for section in document.sections:
        for part in (section.header, section.footer):
            text = "\n".join(p.text.strip() for p in part.paragraphs if p.text.strip())
            if text and Note(text=text) not in blocks:
                blocks.append(Note(text=text))
    for item in document.iter_inner_content():
        if isinstance(item, WordTable):
            rows = [[c.text.strip() for c in row.cells] for row in item.rows]
            blocks.append(Table(rows=rows))
            continue
        if not (text := item.text.strip()):
            continue
        style = (item.style.style_id if item.style else None) or ""
        if found := re.fullmatch(r"Heading(\d)|Title", style):
            blocks.append(Heading(level=int(found[1] or 1), text=text))
        else:
            blocks.append(Paragraph(text=text))
    warnings = []
    if document.element.body.xpath(".//w:txbxContent"):
        warnings.append("text in text boxes is not read")
    return blocks, warnings


def _cell_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, datetime) and not (value.hour or value.minute):
        return value.date().isoformat()
    return str(value).strip()


def read_excel(path: Path) -> Found:
    _check_size(path)
    book = openpyxl.load_workbook(path, data_only=True)
    blocks: list[Block] = []
    for sheet in book.worksheets:
        rows = [[_cell_text(c.value) for c in row] for row in sheet.iter_rows()]
        for area in sheet.merged_cells.ranges:
            value = rows[area.min_row - 1][area.min_col - 1]
            for y in range(area.min_row - 1, area.max_row):
                for x in range(area.min_col - 1, area.max_col):
                    rows[y][x] = value
        first = next((i for i, r in enumerate(rows, 1) if any(r)), None)
        if first:
            table = Table(
                rows=[r for r in rows if any(r)], sheet=sheet.title, first_row=first
            )
            blocks += [Heading(level=1, text=sheet.title), table]
    return blocks, []


# ── PDF ────────────────────────────────────────────────────────────────────


def _repeated(pages: list[list[str]]) -> set[str]:
    """Return the first and last lines that stand on most pages, without digits."""
    if len(pages) < 3:
        return set()
    counts: dict[str, int] = {}
    for lines in pages:
        for line in {re.sub(r"\d+", "#", x) for x in [*lines[:1], *lines[-1:]]}:
            counts[line] = counts.get(line, 0) + 1
    return {line for line, n in counts.items() if n > len(pages) / 2}


def _drawings(
    path: Path, room_pattern: str, library: PdfLibrary
) -> dict[int, list[Block]]:
    """Return the blocks of each page that is a drawing."""
    return {
        page.number: blocks
        for page in drawing_pages(path, library)
        if (blocks := drawing_blocks(page, room_pattern)) is not None
    }


def read_pdf(
    path: Path,
    room_pattern: str = ROOM_PATTERN,
    library: PdfLibrary = PDF_LIBRARY,
) -> Found:
    drawings = _drawings(path, room_pattern, library)
    with pypdfium2.PdfDocument(path) as document:
        pages = [
            []
            if number in drawings
            else [
                x.strip()
                for x in page.get_textpage().get_text_bounded().splitlines()
                if x.strip()
            ]
            for number, page in enumerate(document, 1)
        ]
    repeated = _repeated(pages)
    blocks: list[Block] = []
    notes: dict[str, str] = {}
    warnings = []
    if len(drawings) < len(pages):
        warnings.append("tables are not recognized in PDF text, they are read as prose")
    for number, lines in enumerate(pages, start=1):
        if number in drawings:
            blocks += drawings[number]
            continue
        if not lines:
            warnings.append(f"page {number} has no text, it may be a scan")
            continue
        body = []
        for position, line in enumerate(lines):
            shape = re.sub(r"\d+", "#", line)
            if position in {0, len(lines) - 1} and shape in repeated:
                notes.setdefault(shape, line)
            else:
                body.append(line)
        # A word that is divided at the end of a line is put together again.
        text = re.sub(r"(\w)[-\u00ad\ufffe]\n(?=[a-zäöü])", r"\1", "\n".join(body))
        if text:
            blocks.append(Paragraph(text=" ".join(text.split()), page=number))
    if notes:
        blocks.insert(0, Note(text="\n".join(notes.values()), page=1))
    return blocks, warnings


READERS: dict[str, Callable[[Path], Found]] = {
    ".txt": read_text,
    ".md": read_text,
    ".markdown": read_text,
    ".csv": read_csv,
    ".html": read_html,
    ".htm": read_html,
    ".docx": read_word,
    ".xlsx": read_excel,
    ".pdf": read_pdf,
}


# ── docling ────────────────────────────────────────────────────────────────


def read_docling(
    path: Path,
    room_pattern: str = ROOM_PATTERN,
    library: PdfLibrary = PDF_LIBRARY,
    store: Path | None = None,
) -> Found:
    """Read a PDF, Word or PowerPoint file with docling.

    A drawing is read as before, because docling does not find its fixed fields.
    """
    is_pdf = path.suffix.lower() == ".pdf"
    if not is_pdf:
        _check_size(path)
    drawings = _drawings(path, room_pattern, library) if is_pdf else {}
    document = docling_document(path, store)
    outline, titles = outline_of(path) if is_pdf else ({}, {})
    found = document_blocks(
        document, flat_headings=is_pdf, outline=outline, titles=titles
    )
    blocks = [b for b in found if b.page not in drawings]
    for number in sorted(drawings):
        blocks += drawings[number]
    used = {b.page for b in blocks}
    warnings = [
        f"page {number} has no text, it may be a scan"
        for number in sorted(document.pages)
        if is_pdf and number not in used
    ]
    return blocks, warnings
