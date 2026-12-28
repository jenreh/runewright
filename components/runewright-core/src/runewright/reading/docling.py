"""Read PDF, Word and PowerPoint files with docling, on this machine.

docling finds headings, lists and tables, also in the text of a PDF. It is the
extra ``runewright-core[docling]``. Its models are downloaded once, after that
no file and no text leaves the machine.

Converting is slow, so a converted document can be stored. Its name is a hash of
the file and of the docling version: a change of either converts the file again.
"""

import hashlib
import json
import re
from collections import defaultdict
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING

import pypdfium2

from runewright.reading.domain import (
    Block,
    Heading,
    Note,
    Paragraph,
    ReadingError,
    Table,
)
from runewright.reading.hashing import file_hash

if TYPE_CHECKING:
    from docling.document_converter import DocumentConverter
    from docling_core.types.doc import DoclingDocument

SUFFIXES = frozenset({".pdf", ".docx", ".pptx"})
NOT_INSTALLED = "docling is not installed, add runewright-core[docling]"
NUMBERED = re.compile(r"(\d+(?:\.\d+)*)\.?\s+\S")
# A title, a tab or a row of dots, and the page number
CONTENTS_LINE = re.compile(r"(\t|\.{5,})\s*\d+$")
BULLETS = tuple("•·・‣▪●-–*")
# (title without spaces and signs, page) and the level of a PDF bookmark
type Outline = dict[tuple[str, int], int]
type Titles = dict[tuple[str, int], str]  # the title of each bookmark
CHAPTERS = 2  # the bookmark levels that start on a new page
OUTSIDE = 99  # the level of a heading above the first bookmark
SHORTEST = 8  # characters, for a heading that is the start of a bookmark
# Manuals print these above a warning. They are not the title of a section.
SIGNAL_WORDS = frozenset(
    [
        "ACHTUNG",
        "CAUTION",
        "DANGER",
        "GEFAHR",
        "HINWEIS",
        "IMPORTANT",
        "NOTE",
        "NOTICE",
        "VORSICHT",
        "WARNING",
        "WARNUNG",
        "WICHTIG",
    ]
)


@cache
def _converter() -> DocumentConverter:
    """Load the models once for all files."""
    try:
        from docling.datamodel.base_models import InputFormat  # noqa: PLC0415
        from docling.datamodel.pipeline_options import (  # noqa: PLC0415
            PdfPipelineOptions,
        )
        from docling.document_converter import (  # noqa: PLC0415
            DocumentConverter,
            PdfFormatOption,
        )
    except ImportError as exc:
        raise ReadingError(NOT_INSTALLED) from exc
    options = PdfPipelineOptions(do_ocr=False)  # scans are not read yet
    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )


def _running_heads(document: DoclingDocument) -> list[Block]:
    """Return the heads and feet of many pages. They often name the product.

    A head with the title of one chapter stands on few pages only.
    """
    from docling_core.types.doc import ContentLayer, TextItem  # noqa: PLC0415

    first: dict[str, Note] = {}
    pages: defaultdict[str, set[int]] = defaultdict(set)
    layers = {ContentLayer.FURNITURE}
    for item, _ in document.iterate_items(included_content_layers=layers):
        if not isinstance(item, TextItem) or not item.prov:
            continue
        text = item.text.strip()
        shape = re.sub(r"\d+", "#", text)
        if re.search(r"[^\W\d_]", shape):  # a bare page number says nothing
            first.setdefault(shape, Note(text=text, page=item.prov[0].page_no))
            pages[shape].add(item.prov[0].page_no)
    all_pages = set().union(*pages.values()) if pages else set()
    return [n for shape, n in first.items() if len(pages[shape]) > len(all_pages) / 4]


def _key(title: str) -> str:
    return re.sub(r"\W+", "", title.casefold())


def outline_of(path: Path) -> tuple[Outline, Titles]:
    """Return the bookmarks of a PDF. They hold the true levels of the headings."""
    found: Outline = {}
    titles: Titles = {}
    with pypdfium2.PdfDocument(path) as document:
        for mark in document.get_toc(max_depth=10):
            if target := mark.get_dest():
                index = target.get_index()
                if index is not None:
                    title = mark.get_title().strip()
                    found[_key(title), index + 1] = mark.level + 1
                    titles[_key(title), index + 1] = title
    return found, titles


class _Levels:
    """Finds the level of each heading of a PDF."""

    def __init__(self, outline: Outline) -> None:
        self.outline = outline
        self.depth = 0  # of the last bookmarked or numbered heading
        self.chapter = 0

    def bookmark(self, text: str, page: int | None) -> int | None:
        """Return the level if *text* is a bookmark, or the start of a long one."""
        key = _key(text)
        if level := self.outline.get((key, page or 0)):
            return level
        if len(key) < SHORTEST:
            return None
        found = (
            level
            for (title, at), level in self.outline.items()
            if at == page and title.startswith(key)
        )
        return next(found, None)

    def of(self, text: str, page: int | None) -> int:
        if self.outline:
            if level := self.bookmark(text, page):
                self.depth = level
                return level
            return self.depth + 1 if self.depth else OUTSIDE
        if number := NUMBERED.match(text):
            parts = [int(p) for p in number[1].split(".")]
            # A step "1" or a model "33" inside chapter 12 starts no chapter.
            follows = not self.chapter or 0 <= parts[0] - self.chapter <= 2
            if len(parts) > 1 or follows:
                self.chapter, self.depth = parts[0], len(parts)
                return self.depth
        return self.depth + 1


def _add_chapters(blocks: list[Block], outline: Outline, titles: Titles) -> None:
    """Add the chapters whose title docling did not find on their first page."""
    shown = {(_key(b.text), b.page) for b in blocks if isinstance(b, Heading)}
    for (key, page), title in sorted(titles.items(), key=lambda x: -x[0][1]):
        level = outline[key, page]
        found = any(at == page and key.startswith(k) for k, at in shown if k)
        if level > CHAPTERS or found:
            continue
        for index, block in enumerate(blocks):
            if block.page == page and not isinstance(block, Note):
                blocks.insert(index, Heading(level=level, text=title, page=page))
                break


def document_blocks(
    document: DoclingDocument,
    *,
    flat_headings: bool = False,
    outline: Outline | None = None,
    titles: Titles | None = None,
) -> list[Block]:
    """Return the blocks of a docling document, in reading order.

    A table of contents is left out. With *flat_headings*, as for a PDF, the
    level of a heading comes from the *outline* or from its number, and any
    other heading stands below the last of these.
    """
    from docling_core.types.doc import (  # noqa: PLC0415
        DocItemLabel,
        SectionHeaderItem,
        TableItem,
        TextItem,
        TitleItem,
    )

    blocks = _running_heads(document)
    levels = _Levels(outline or {})
    for item, _ in document.iterate_items():
        if isinstance(item, TableItem):
            if item.label != DocItemLabel.DOCUMENT_INDEX:
                rows = [[c.text.strip() for c in row] for row in item.data.grid]
                page = item.prov[0].page_no if item.prov else None
                caption = item.caption_text(document)
                blocks.append(Table(rows=rows, page=page, caption=caption))
            continue
        if not isinstance(item, TextItem) or not (
            text := item.text.replace("\ufeff", "").strip()
        ):
            continue
        if all(CONTENTS_LINE.search(line.rstrip()) for line in text.splitlines()):
            continue
        page = item.prov[0].page_no if item.prov else None
        if isinstance(item, TitleItem):
            blocks.append(Heading(level=1, text=text, page=page))
        elif isinstance(item, SectionHeaderItem):
            sentence = flat_headings and (
                text.startswith(BULLETS) or text.endswith((".", "。"))
            )
            if sentence or text.rstrip(":!") in SIGNAL_WORDS:
                blocks.append(Paragraph(text=text, page=page))
                continue
            level = levels.of(text, page) if flat_headings else item.level
            blocks.append(Heading(level=level, text=text, page=page))
        elif (_key(text), page or 0) in levels.outline:  # docling read it as text
            level = levels.of(text, page)
            blocks.append(Heading(level=level, text=text, page=page))
        elif item.label != DocItemLabel.CAPTION:  # a table holds its caption
            blocks.append(Paragraph(text=text, page=page))
    _add_chapters(blocks, outline or {}, titles or {})
    return blocks


def _artifact_hash(path: Path) -> str:
    """Name what docling makes of *path*, without converting it."""
    try:
        versions = [version(name) for name in ("docling-slim", "docling-core")]
    except PackageNotFoundError as exc:
        raise ReadingError(NOT_INSTALLED) from exc
    content = file_hash(path)
    # The suffix selects the format. Change "no-ocr" with the pipeline options.
    parts = [content, path.suffix.lower(), "no-ocr", *versions]
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


def docling_document(path: Path, store: Path | None = None) -> DoclingDocument:
    """Convert *path*, or return the document that *store* holds for it."""
    if store is None:
        return _converter().convert(path).document
    from docling_core.types.doc import DoclingDocument  # noqa: PLC0415

    entry = store / f"{_artifact_hash(path)}.json"
    if entry.exists():
        try:
            return DoclingDocument.model_validate_json(entry.read_bytes())
        except ValueError:
            pass  # damaged: convert again and replace it
    document = _converter().convert(path).document
    store.mkdir(parents=True, exist_ok=True)
    partial = entry.with_suffix(".part")
    partial.write_text(json.dumps(document.export_to_dict()), encoding="utf-8")
    partial.replace(entry)
    return document
