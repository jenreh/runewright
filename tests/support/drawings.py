"""Drawings that are invented here and written as PDF files."""

from pathlib import Path

import pymupdf

TITLE_BLOCK = {
    "Drawing No": "M-1001",
    "Revision": "B",
    "Title": "Pump unit",
    "Scale": "1:5",
}


def _page(document: pymupdf.Document) -> pymupdf.Page:
    page = document.new_page(width=842, height=595)
    # line work, as every drawing has it
    for i in range(8):
        page.draw_line((40 + i * 30, 40), (40 + i * 30, 200))
    return page


def _text(page: pymupdf.Page, x: float, y: float, text: str) -> None:
    page.insert_text((x, y), text, fontsize=9)


def _grid(page: pymupdf.Page, x: float, y: float, rows: list[list[str]]) -> None:
    widths = [40, 120, 40]
    edges = [x + sum(widths[:i]) for i in range(len(widths) + 1)]
    for n in range(len(rows) + 1):
        page.draw_line((edges[0], y + n * 16), (edges[-1], y + n * 16))
    for edge in edges:
        page.draw_line((edge, y), (edge, y + len(rows) * 16))
    for n, row in enumerate(rows):
        for edge, cell in zip(edges, row, strict=False):
            _text(page, edge + 3, y + n * 16 + 12, cell)


def mechanical(
    path: Path,
    *,
    fields: dict[str, str] = TITLE_BLOCK,
    bottom_up: bool = False,
) -> Path:
    document = pymupdf.open()
    page = _page(document)
    _text(page, 60, 260, "All dimensions in mm, edges 0.5 x 45")
    header = ["Pos", "Description", "Qty"]
    parts = [["1", "Impeller IW-3", "1"], ["2", "Mechanical seal", "2"]]
    rows = [*parts[::-1], header] if bottom_up else [header, *parts]
    _grid(page, 560, 360, rows)
    # a label beside its value, and one with its value below it
    for n, (label, value) in enumerate(fields.items()):
        if n % 2:
            _text(page, 560, 470 + n * 26, f"{label}: {value}")
        else:
            _text(page, 560, 470 + n * 26, label)
            _text(page, 660, 470 + n * 26, value)
    document.save(path)
    return path


def floor_plan(path: Path) -> Path:
    document = pymupdf.open()
    page = _page(document)
    for x, number, name, area in (
        (100, "R-012", "Machine room", "48 m²"),
        (300, "R-105", "Control room", "20,5 m2"),
    ):
        _text(page, x, 300, number)
        _text(page, x, 312, name)
        _text(page, x, 324, area)
    _text(page, 600, 300, "3000")
    _text(page, 560, 500, "Drawing No: A-200")
    _text(page, 560, 520, "Building: B")
    _text(page, 560, 540, "Floor: Basement")
    document.save(path)
    return path
