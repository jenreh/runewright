"""Figures in the running text of a PDF. All pages are invented."""

import math
from collections.abc import Callable
from pathlib import Path

import pymupdf
import pytest
from runewright.evidence import Evidence
from runewright.reading import read_documents

type Draw = Callable[[pymupdf.Page], None]

BEFORE = "The pump stands on four feet."
AFTER = "Do not lift the pump at its motor."


def _records(path: Path, *pages: Draw) -> list[Evidence]:
    with pymupdf.open() as document:
        for draw in pages:
            draw(document.new_page(width=600, height=800))
        document.save(path)
    result = read_documents([path])
    assert not result.errors
    return result.records


def _photo(page: pymupdf.Page, box: tuple[float, float, float, float]) -> None:
    pixels = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 8, 8), False)
    pixels.clear_with(120)
    page.insert_image(box, pixmap=pixels, keep_proportion=False)


def _wheel(page: pymupdf.Page, x: float, y: float, size: float) -> None:
    """A drawing of lines: a circle with 36 spokes."""
    page.draw_circle((x, y), size)
    for n in range(36):
        turn = math.tau * (n + 0.5) / 36
        end = x + size * math.cos(turn), y + size * math.sin(turn)
        page.draw_line((x, y), end)


def _kinds(records: list[Evidence]) -> list[str]:
    return [r.kind for r in records]


@pytest.mark.parametrize("caption", ["Figure 3: Feet of the pump", "Abb. 3 Pumpenfuß"])
def test_a_picture_is_a_figure_with_its_caption(tmp_path: Path, caption: str) -> None:
    def page(page: pymupdf.Page) -> None:
        page.insert_text((100, 100), BEFORE)
        _photo(page, (100, 120, 300, 240))
        page.insert_text((100, 256), caption)
        page.insert_text((100, 280), AFTER)

    prose, figure = _records(tmp_path / "a.pdf", page)

    assert prose.text == f"{BEFORE}\n{caption} {AFTER}", "it is one passage"
    assert [figure.kind, figure.page, figure.text] == ["figure", 1, caption]
    assert figure.bbox == (100, 120, 300, 240)


def test_a_figure_above_all_text_comes_first(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        _photo(page, (100, 60, 300, 180))
        page.insert_text((100, 280), AFTER)

    figure, prose = _records(tmp_path / "a.pdf", page)

    assert [figure.kind, figure.text, prose.text] == ["figure", "", AFTER]


def test_a_drawing_of_lines_is_a_figure(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        page.insert_text((100, 100), BEFORE)
        _wheel(page, 200, 250, 60)
        _wheel(page, 280, 250, 20)
        _wheel(page, 200, 500, 60)

    assert _kinds(_records(tmp_path / "a.pdf", page)) == ["prose", "figure", "figure"]


def _circuit(page: pymupdf.Page) -> None:
    """Few lines, and only the switch is slanted."""
    for a, b in (
        ((100, 150), (180, 150)),
        ((180, 150), (195, 140)),
        ((198, 150), (300, 150)),
        ((300, 150), (300, 230)),
        ((300, 230), (100, 230)),
        ((100, 230), (100, 150)),
    ):
        page.draw_line(a, b)


def test_a_caption_makes_a_simple_drawing_a_figure(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        _circuit(page)
        page.insert_text((100, 250), "Figure 4: Switch of the pump")

    def without_caption(page: pymupdf.Page) -> None:
        _circuit(page)
        page.insert_text((100, 250), AFTER)

    records = _records(tmp_path / "a.pdf", page, without_caption)

    assert [(r.kind, r.page) for r in records] == [
        ("figure", 1),
        ("prose", 1),
        ("prose", 2),
    ]
    assert records[0].bbox == (100, 140, 300, 230)


def _warning(page: pymupdf.Page) -> None:
    """An icon beside a text between two lines."""
    for y in (90, 150):
        page.draw_line((85, y), (500, y))
    page.draw_line((85, 90), (85, 150))
    _wheel(page, 72, 105, 12)


def _framed_icon(page: pymupdf.Page) -> None:
    page.draw_rect((60, 60, 500, 300), radius=0.1)
    _photo(page, (70, 70, 95, 95))


def _icon(page: pymupdf.Page) -> None:
    _photo(page, (60, 90, 85, 115))
    _wheel(page, 72, 150, 12)


def _rounded_frame(page: pymupdf.Page) -> None:
    page.draw_rect((60, 60, 500, 300), radius=0.1)


def _background(page: pymupdf.Page) -> None:
    _photo(page, (0, 0, 600, 800))


@pytest.mark.parametrize(
    "draw", [_icon, _warning, _framed_icon, _rounded_frame, _background]
)
def test_not_every_picture_is_a_figure(tmp_path: Path, draw: Draw) -> None:
    def page(page: pymupdf.Page) -> None:
        draw(page)
        page.insert_text((100, 100), BEFORE)

    assert _kinds(_records(tmp_path / "a.pdf", page)) == ["prose"]


def test_a_picture_in_a_table_belongs_to_the_table(tmp_path: Path) -> None:
    def page(page: pymupdf.Page) -> None:
        for y in (100, 120, 200, 220):
            page.draw_line((100, y), (400, y))
        for x in (100, 250, 400):
            page.draw_line((x, 100), (x, 220))
        for n, (part, mass) in enumerate((("Part", "Mass"), ("Feet", "2 kg"))):
            page.insert_text((104, 114 + n * 20), part)
            page.insert_text((254, 114 + n * 20), mass)
        page.insert_text((104, 214), "Wheel")
        _photo(page, (300, 125, 380, 195))

    assert _kinds(_records(tmp_path / "a.pdf", page)) == ["table"]


def test_a_page_with_only_a_picture_is_still_a_scan(tmp_path: Path) -> None:
    path = tmp_path / "a.pdf"
    records = _records(
        path,
        _background,
        lambda page: _photo(page, (99, 99, 300, 300)),
    )

    assert [(r.kind, r.page) for r in records] == [("figure", 2)]
    assert [w for w in read_documents([path]).warnings if "no text" in w] == [
        "a.pdf: page 1 has no text, it may be a scan",
        "a.pdf: page 2 has no text, it may be a scan",
    ]
