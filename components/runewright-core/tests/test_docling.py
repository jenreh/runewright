"""The docling reader. It runs only where the extra ``docling`` is installed."""

from pathlib import Path

import docx
import pytest

pytest.importorskip("docling")

from docling_core.types.doc import (
    ContentLayer,
    DocItemLabel,
    DoclingDocument,
    ProvenanceItem,
    TableCell,
    TableData,
)
from docling_core.types.doc.base import BoundingBox
from runewright.reading import docling, read_documents
from runewright.reading.docling import document_blocks
from runewright.reading.domain import Heading, Note, Paragraph, Table


def _prov(page: int) -> ProvenanceItem:
    box = BoundingBox(l=0, t=1, r=1, b=0)
    return ProvenanceItem(page_no=page, bbox=box, charspan=(0, 1))


def _cell(text: str, row: int, column: int) -> TableCell:
    return TableCell(
        text=text,
        start_row_offset_idx=row,
        end_row_offset_idx=row + 1,
        start_col_offset_idx=column,
        end_col_offset_idx=column + 1,
    )


def test_maps_headings_text_tables_and_running_heads() -> None:
    document = DoclingDocument(name="manual")
    for page in (1, 2):
        document.add_text(
            DocItemLabel.PAGE_HEADER,
            f"SCANNER X {page}",
            prov=_prov(page),
            content_layer=ContentLayer.FURNITURE,
        )
    document.add_heading("Mounting", level=2, prov=_prov(1))
    document.add_list_item("Fix the scanner.", prov=_prov(1))
    cells = [
        _cell(t, r, c)
        for r, row in enumerate([["Type", "Range"], ["A", "4 m"]])
        for c, t in enumerate(row)
    ]
    data = TableData(table_cells=cells, num_rows=2, num_cols=2)
    document.add_table(data, prov=_prov(2))

    blocks = document_blocks(document)

    assert blocks == [
        Note(text="SCANNER X 1", page=1),
        Heading(level=2, text="Mounting", page=1),
        Paragraph(text="Fix the scanner.", page=1),
        Table(rows=[["Type", "Range"], ["A", "4 m"]], page=2),
    ]


def test_reads_a_word_file_with_docling(tmp_path) -> None:
    source = docx.Document()
    source.add_heading("Travel", level=1)
    source.add_paragraph("Employees book trains in second class.")
    table = source.add_table(rows=2, cols=2)
    for y, row in enumerate([["Country", "Rate"], ["DE", "28"]]):
        for x, text in enumerate(row):
            table.cell(y, x).text = text
    source.save(str(tmp_path / "travel.docx"))

    result = read_documents([tmp_path], parser="docling")

    assert result.errors == []
    assert [(r.kind, r.section) for r in result.records] == [
        ("prose", "Travel"),
        ("table", "Travel"),
    ]
    assert result.records[1].data["rows"] == [["DE", "28"]]


def test_nests_pdf_headings_by_their_numbers() -> None:
    """docling gives every heading of a PDF the same level."""
    document = DoclingDocument(name="manual")
    for text in ["4 Mounting", "4.1 Distance", "Overview", "DANGER", "5 Wiring"]:
        document.add_heading(text, prov=_prov(1))

    blocks = document_blocks(document, flat_headings=True)

    assert blocks == [
        Heading(level=1, text="4 Mounting", page=1),
        Heading(level=2, text="4.1 Distance", page=1),
        Heading(level=3, text="Overview", page=1),
        Paragraph(text="DANGER", page=1),  # a safety word is no section
        Heading(level=1, text="5 Wiring", page=1),
    ]


def test_keeps_only_running_heads_of_many_pages() -> None:
    document = DoclingDocument(name="manual")
    for page in range(1, 9):
        chapter = "Mounting" if page == 3 else "Scanner X"
        document.add_text(
            DocItemLabel.PAGE_HEADER,
            chapter,
            prov=_prov(page),
            content_layer=ContentLayer.FURNITURE,
        )

    assert document_blocks(document) == [Note(text="Scanner X", page=1)]


def test_takes_heading_levels_from_the_bookmarks() -> None:
    document = DoclingDocument(name="manual")
    for text in ["Safety", "1.1  Signs", "Details", "Wiring"]:
        document.add_heading(text, prov=_prov(1))
    outline = {("safety", 1): 1, ("11signs", 1): 2, ("wiring", 1): 1}

    blocks = document_blocks(document, flat_headings=True, outline=outline)

    assert [b.level for b in blocks if isinstance(b, Heading)] == [1, 2, 3, 1]


@pytest.mark.parametrize(
    "text",
    [
        "10. Press the OK button.",
        "· Lay the earth wire with care",
        "・Areas where the unit can deliver hot wind",
    ],
)
def test_reads_a_sentence_or_bullet_as_text_not_as_a_heading(text) -> None:
    document = DoclingDocument(name="manual")
    document.add_heading(text, prov=_prov(1))

    assert document_blocks(document, flat_headings=True) == [
        Paragraph(text=text, page=1)
    ]


def test_a_number_that_does_not_follow_is_no_chapter() -> None:
    document = DoclingDocument(name="manual")
    for text in ["12 Controls", "1 Settings", "33 SRR25ZS-W", "13 Errors"]:
        document.add_heading(text, prov=_prov(1))

    blocks = document_blocks(document, flat_headings=True)

    assert [b.level for b in blocks if isinstance(b, Heading)] == [1, 2, 2, 1]


def test_a_heading_before_the_first_bookmark_holds_no_chapter() -> None:
    document = DoclingDocument(name="manual")
    document.add_heading("Contents", prov=_prov(1))
    document.add_heading("Safety", prov=_prov(1))

    blocks = document_blocks(document, flat_headings=True, outline={("safety", 1): 2})

    first, second = blocks[:2]
    assert isinstance(first, Heading)
    assert isinstance(second, Heading)
    assert first.level > second.level


def test_finds_a_bookmarked_heading_that_docling_split_or_read_as_text() -> None:
    document = DoclingDocument(name="manual")
    document.add_heading("4.1 Wall units SRK20", prov=_prov(1))
    document.add_text(DocItemLabel.TEXT, "4.2 Ducts", prov=_prov(1))
    outline = {("41wallunitssrk20andoutdoorunits", 1): 2, ("42ducts", 1): 2}

    blocks = document_blocks(document, flat_headings=True, outline=outline)

    assert blocks == [
        Heading(level=2, text="4.1 Wall units SRK20", page=1),
        Heading(level=2, text="4.2 Ducts", page=1),
    ]


def test_adds_a_chapter_bookmark_that_no_heading_shows() -> None:
    document = DoclingDocument(name="manual")
    document.add_heading("2 Safety", prov=_prov(1))
    document.add_text(DocItemLabel.TEXT, "Wear gloves.", prov=_prov(2))
    outline = {("2safety", 1): 1, ("3transport", 2): 1}
    titles = {("3transport", 2): "3 Transport"}

    blocks = document_blocks(
        document, flat_headings=True, outline=outline, titles=titles
    )

    assert blocks[1:] == [
        Heading(level=1, text="3 Transport", page=2),
        Paragraph(text="Wear gloves.", page=2),
    ]


def test_leaves_out_the_lines_of_a_table_of_contents() -> None:
    document = DoclingDocument(name="policy")
    document.add_heading("V .  Holidays\t4", level=2)
    document.add_text(DocItemLabel.TEXT, "Introduction\t2\nScope\t3")
    document.add_text(DocItemLabel.TEXT, "Sick leave .......... 12")
    document.add_text(DocItemLabel.TEXT, "Holidays last 30 days.")

    assert document_blocks(document) == [Paragraph(text="Holidays last 30 days.")]


def _word(path: Path, text: str) -> None:
    source = docx.Document()
    source.add_paragraph(text)
    source.save(str(path))


@pytest.fixture
def conversions(monkeypatch) -> list[Path]:
    """The files that docling converts."""
    converted: list[Path] = []
    real = docling._converter()

    class Counting:
        def convert(self, path: Path):
            converted.append(path)
            return real.convert(path)

    monkeypatch.setattr(docling, "_converter", Counting)
    return converted


def _read(folder: Path, cache: Path) -> list[str]:
    result = read_documents([folder], parser="docling", cache=cache)
    assert result.errors == []
    return [r.text for r in result.records]


def test_a_rerun_reads_the_stored_document(tmp_path, conversions) -> None:
    documents, cache = tmp_path / "documents", tmp_path / "cache"
    documents.mkdir()
    _word(documents / "pump.docx", "Pump P-1 runs.")

    first = _read(documents, cache)
    second = _read(documents, cache)

    assert first == second == ["Pump P-1 runs."]
    assert len(conversions) == 1


def test_converts_a_changed_file_again(tmp_path, conversions) -> None:
    documents, cache = tmp_path / "documents", tmp_path / "cache"
    documents.mkdir()
    _word(documents / "pump.docx", "Pump P-1 runs.")
    _read(documents, cache)
    _word(documents / "pump.docx", "Pump P-1 stands.")

    assert _read(documents, cache) == ["Pump P-1 stands."]
    assert len(conversions) == 2


def test_converts_again_after_a_new_docling(tmp_path, conversions, monkeypatch) -> None:
    documents, cache = tmp_path / "documents", tmp_path / "cache"
    documents.mkdir()
    _word(documents / "pump.docx", "Pump P-1 runs.")
    _read(documents, cache)
    monkeypatch.setattr(docling, "version", lambda _: "999")

    _read(documents, cache)

    assert len(conversions) == 2


def test_converts_again_if_the_stored_document_is_damaged(
    tmp_path, conversions
) -> None:
    documents, cache = tmp_path / "documents", tmp_path / "cache"
    documents.mkdir()
    _word(documents / "pump.docx", "Pump P-1 runs.")
    _read(documents, cache)
    for entry in cache.glob("*.json"):
        entry.write_text("{broken", encoding="utf-8")

    assert _read(documents, cache) == ["Pump P-1 runs."]
    assert _read(documents, cache) == ["Pump P-1 runs."]
    assert len(conversions) == 2
