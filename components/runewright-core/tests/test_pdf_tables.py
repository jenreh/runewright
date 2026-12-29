"""Tables in the running text of a PDF. All pages are invented."""

import time
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path

import pymupdf
import pytest
from runewright.evidence import Evidence
from runewright.reading import read_documents

HEADER = ["Part", "Mass", "Material"]
ROWS = [["Shaft", "2 kg", "Steel"], ["Wheel", "5 kg", "Bronze"]]
EDGES = [100, 220, 300, 400]
GRAY = (0.8, 0.8, 0.8)

type Draw = Callable[[pymupdf.Page], None]


def _pdf(path: Path, *pages: Draw) -> Path:
    with pymupdf.open() as document:
        for draw in pages:
            draw(document.new_page(width=600, height=800))
        document.save(path)
    return path


def _text(page: pymupdf.Page, x: float, y: float, text: str) -> None:
    for number, line in enumerate(text.split("\n")):
        page.insert_text((x, y + number * 11), line, fontsize=9)


def _cells(page: pymupdf.Page, top: float, rows: list[list[str]]) -> None:
    for n, row in enumerate(rows):
        for x, cell in zip(EDGES, row, strict=False):
            _text(page, x + 4, top + n * 20 + 13, cell)


def _levels(
    page: pymupdf.Page, top: float, rows: int, left: float = 100, right: float = 400
) -> None:
    for n in range(rows + 1):
        page.draw_line((left, top + n * 20), (right, top + n * 20))


def _uprights(
    page: pymupdf.Page, top: float, rows: int, edges: list[int] = EDGES
) -> None:
    for x in edges:
        page.draw_line((x, top), (x, top + rows * 20))


def _table(page: pymupdf.Page, top: float, rows: list[list[str]]) -> None:
    _levels(page, top, len(rows))
    _uprights(page, top, len(rows))
    _cells(page, top, rows)


def _records(path: Path) -> list[Evidence]:
    result = read_documents([path])
    assert not result.errors
    return result.records


def _only_table(path: Path) -> Evidence:
    [table] = [r for r in _records(path) if r.kind == "table"]
    return table


def test_a_table_stands_between_the_text_around_it(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        _text(page, 100, 100, "The pump has two parts that wear out.")
        _table(page, 120, [HEADER, *ROWS])
        _text(page, 100, 220, "Order both parts together.")

    before, table, after = _records(_pdf(tmp_path / "a.pdf", page))

    assert before.text == "The pump has two parts that wear out."
    assert [table.kind, table.page] == ["table", 1]
    assert table.data["header"] == HEADER
    assert table.data["rows"] == ROWS
    assert after.text == "Order both parts together."


@pytest.mark.parametrize("label", ["Table 4: Wearing parts", "Tab. 4 Wearing parts"])
def test_the_line_above_a_table_is_its_caption(tmp_path: Path, label: str) -> None:
    def page(page: pymupdf.Page) -> None:
        _text(page, 100, 100, "The pump has two parts that wear out.")
        _text(page, 100, 115, label)
        _table(page, 120, [HEADER, *ROWS])

    prose, table = _records(_pdf(tmp_path / "a.pdf", page))

    assert table.data["caption"] == label
    assert label not in prose.text


def test_a_table_without_lines_at_its_sides_keeps_all_columns(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        _levels(page, 120, 3)
        _uprights(page, 120, 3, EDGES[1:-1])
        _cells(page, 120, [HEADER, *ROWS])

    table = _only_table(_pdf(tmp_path / "a.pdf", page))

    assert table.data["header"] == HEADER
    assert table.data["rows"] == ROWS


def test_a_table_can_be_as_wide_as_the_page(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        _levels(page, 120, 3, 10, 590)
        _uprights(page, 120, 3, [10, 220, 300, 590])
        _cells(page, 120, [HEADER, *ROWS])

    assert _only_table(_pdf(tmp_path / "a.pdf", page)).data["rows"] == ROWS


def test_a_merged_cell_counts_for_each_place_that_it_covers(tmp_path: Path) -> None:
    """As in Word, Excel and HTML files."""

    def page(page: pymupdf.Page) -> None:
        # The first column joins two rows, and the last row joins two columns.
        for y, left in ((120, 100), (140, 100), (160, 220), (180, 100), (200, 100)):
            page.draw_line((left, y), (400, y))
        _uprights(page, 120, 4, [100, 220, 400])
        page.draw_line((300, 120), (300, 180))
        _cells(page, 120, [HEADER])
        _text(page, 104, 153, "Shaft of the\nsmall pump")
        _cells(page, 140, [["", "2 kg", "Steel"], ["", "3 kg", "Bronze"]])
        _cells(page, 180, [["Wheel", "not known", ""]])

    table = _only_table(_pdf(tmp_path / "a.pdf", page))

    assert table.data["rows"] == [
        ["Shaft of the small pump", "2 kg", "Steel"],
        ["Shaft of the small pump", "3 kg", "Bronze"],
        ["Wheel", "not known", "not known"],
    ]


def test_rows_between_shaded_rows_keep_their_columns(tmp_path: Path) -> None:
    """Only the shaded rows have edges, and below the last row is one line."""

    def page(page: pymupdf.Page) -> None:
        for top in (120, 160):
            for left, right in pairwise(EDGES):
                page.draw_rect((left, top, right, top + 20), color=None, fill=GRAY)
        page.draw_line((100, 200), (400, 200))
        _cells(page, 120, [HEADER, *ROWS, ["Seal", "1 kg", "Rubber"]])
        _text(page, 100, 215, "Order all parts together.")

    table = _only_table(_pdf(tmp_path / "a.pdf", page))

    assert table.data["header"] == HEADER
    assert table.data["rows"] == [*ROWS, ["Seal", "1 kg", "Rubber"]]


def test_a_word_that_is_divided_in_a_cell_is_put_together(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        for y in (120, 140, 180):
            page.draw_line((100, y), (400, y))
        for x in EDGES:
            page.draw_line((x, 120), (x, 180))
        _cells(page, 120, [HEADER])
        _text(page, 104, 153, "Mechanical\nshaft seal-\ning")
        _text(page, 224, 153, "1 kg")

    [row] = _only_table(_pdf(tmp_path / "a.pdf", page)).data["rows"]
    assert row == ["Mechanical shaft sealing", "1 kg", ""]


def test_a_word_that_is_divided_in_the_text_is_put_together(tmp_path: Path) -> None:
    text = "Do not run the pump with-\nout water in the MPS-\nControl."
    path = _pdf(tmp_path / "a.pdf", lambda page: _text(page, 100, 100, text))

    [prose] = _records(path)
    assert prose.text == "Do not run the pump without water in the MPS-Control."


@pytest.mark.parametrize("turn", [90, 270])
def test_a_table_can_stand_sideways_on_the_page(tmp_path: Path, turn: int) -> None:
    upright = pymupdf.open(
        _pdf(tmp_path / "upright.pdf", lambda page: _table(page, 120, [HEADER, *ROWS]))
    )

    def page(page: pymupdf.Page) -> None:
        page.show_pdf_page(page.rect, upright, 0, rotate=turn)

    table = _only_table(_pdf(tmp_path / "a.pdf", page))

    assert table.data["header"] == HEADER
    assert table.data["rows"] == ROWS


def _note(page: pymupdf.Page) -> None:
    """A warning between two lines."""
    _levels(page, 120, 1)
    _text(page, 104, 133, "Danger of burning")


def _box(page: pymupdf.Page) -> None:
    page.draw_rect((100, 120, 400, 200))
    page.draw_line((100, 140), (400, 140))
    _text(page, 104, 133, "Danger")
    _text(page, 104, 163, "The housing is hot.")


def _chart(page: pymupdf.Page) -> None:
    _levels(page, 120, 6)
    _uprights(page, 120, 6)
    for n in range(6):
        _text(page, 80, 124 + n * 20, str(60 - n * 10))
    _text(page, 224, 163, "Heating")


def _named_curves(page: pymupdf.Page) -> None:
    """A chart whose names stand on the lines of its grid."""
    _levels(page, 120, 6)
    _uprights(page, 120, 6)
    for n in range(6):
        _text(page, EDGES[1 + n % 2] - 8, 133 + n * 20, f"N{70 - n * 10}")
        _text(page, 104 + 40 * (n % 2), 133 + n * 20, "Fan")


def _dimensions(page: pymupdf.Page) -> None:
    """A housing with its measures. The lines for the measures end anywhere."""
    page.draw_rect((100, 120, 400, 240))
    for n, y in enumerate((150, 180, 210)):
        page.draw_line((100, y), (330 + n * 20, y))
        for x in (110, 230):
            _text(page, x, y - 8, str(460 + n + x))
    page.draw_line((200, 105), (200, 225))
    page.draw_line((300, 135), (300, 255))


@pytest.mark.parametrize("draw", [_note, _box, _chart, _named_curves, _dimensions])
def test_not_everything_with_lines_is_a_table(tmp_path: Path, draw: Draw) -> None:
    kinds = {r.kind for r in _records(_pdf(tmp_path / "a.pdf", draw))}

    assert kinds == {"prose"}


def test_lines_that_the_page_does_not_show_are_left_out(tmp_path: Path) -> None:
    large = pymupdf.open(
        _pdf(tmp_path / "large.pdf", lambda page: _table(page, 120, [HEADER, *ROWS]))
    )

    def page(page: pymupdf.Page) -> None:
        # Only the empty part below the table is shown, at the place of the text.
        page.show_pdf_page(
            pymupdf.Rect(0, 100, 600, 200),
            large,
            0,
            clip=pymupdf.Rect(0, 300, 600, 400),
        )
        _cells(page, 120, [HEADER, *ROWS])
        page.draw_line((100, 900), (400, 900))

    assert {r.kind for r in _records(_pdf(tmp_path / "a.pdf", page))} == {"prose"}


def test_a_table_goes_on_on_the_next_page(tmp_path: Path) -> None:
    def first(page: pymupdf.Page) -> None:
        _table(page, 120, [HEADER, *ROWS])

    def second(page: pymupdf.Page) -> None:
        _table(page, 60, [HEADER, ["Seal", "1 kg", "Rubber"]])
        _text(page, 100, 220, "Order all parts together.")

    table, prose = _records(_pdf(tmp_path / "a.pdf", first, second))

    assert table.data["rows"] == [*ROWS, ["Seal", "1 kg", "Rubber"]]
    assert [table.page, table.data["pages"], prose.page] == [1, [1, 2], 2]


def test_a_detailed_picture_does_not_hold_up_the_reading(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        shape = page.new_shape()
        for n in range(6000):
            x, y = 40 + n % 100 * 5.1, 300 + n // 100 * 7.3
            shape.draw_line((x, y), (x + 4, y))
            shape.draw_line((x, y), (x, y + 6))
        shape.finish()
        shape.commit()
        _table(page, 120, [HEADER, *ROWS])

    path = _pdf(tmp_path / "a.pdf", page)
    start = time.perf_counter()
    table = _only_table(path)

    assert table.data["rows"] == ROWS
    assert time.perf_counter() - start < 3
