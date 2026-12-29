"""Small files of every type. All their texts are invented."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import NamedTuple

import docx
import openpyxl
import pptx
import pymupdf

PUMP = "The pump P-101 stands in the machine room and moves the water of the tank."
PUMPE = "Die Pumpe steht in dem Raum und ist mit dem Behälter für das Wasser verbunden."


def pdf(path: Path, *pages: str) -> Path:
    """Write a PDF with one text for each page. An empty text is a scan."""
    with pymupdf.open() as document:
        for text in pages or (PUMP,):
            document.new_page().insert_text((60, 80), text, fontsize=9)
        document.save(path)
    return path


def manual(path: Path, pages: int) -> Path:
    """Write a PDF with a table on page 2, a picture on 3 and both on page 4.

    Page 4 also has so much text that it does not fit into a small picture.
    """
    pixel = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 4, 4), False)
    pixel.clear_with(90)
    with pymupdf.open() as document:
        for number in range(1, pages + 1):
            page = document.new_page()
            text = f"{PUMP}\n" * (60 if number == 4 else 1)
            page.insert_text((60, 60), text, fontsize=5)
            if number in {2, 4}:
                _table(page, 520)
            if number in {3, 4}:
                page.insert_image((60, 600, 260, 720), pixmap=pixel)
        document.save(path)
    return path


def _table(page: pymupdf.Page, top: int) -> None:
    for y in (top, top + 20, top + 40):
        page.draw_line((60, y), (260, y))
    for x in (60, 160, 260):
        page.draw_line((x, top), (x, top + 40))
    for n, cells in enumerate((("Part", "Mass"), ("Shaft", "2 kg"))):
        for x, cell in zip((64, 164), cells, strict=True):
            page.insert_text((x, top + 14 + 20 * n), cell, fontsize=9)


def word(path: Path) -> Path:
    document = docx.Document()
    document.add_heading("Pump unit", level=1)
    document.add_paragraph(PUMP)
    table = document.add_table(rows=3, cols=2)
    for row, cells in zip(
        table.rows, [("Part", "Mass"), ("Shaft", "2"), ("Wheel", "5")], strict=True
    ):
        for cell, text in zip(row.cells, cells, strict=True):
            cell.text = text
    document.save(str(path))
    return path


def excel(path: Path) -> Path:
    book = openpyxl.Workbook()
    for row in (("Part", "Mass"), ("Shaft", 2), ("Wheel", 5)):
        book.active.append(row)
    book.save(path)
    return path


def powerpoint(path: Path, slides: int = 2) -> Path:
    show = pptx.Presentation()
    for number in range(1, slides + 1):
        slide = show.slides.add_slide(show.slide_layouts[0])
        slide.shapes.title.text = f"Pump unit {number}"
    show.save(str(path))
    return path


def one_of_each(folder: Path) -> dict[str, Path]:
    """Write one file of every type that can be uploaded."""
    texts = {
        "parts.csv": "Part;Mass\nShaft;2\nWheel;5\n",
        "page.html": f"<!doctype html><html><body><h1>Pump</h1><p>{PUMP}</p></body>",
    }
    for name, content in texts.items():
        (folder / name).write_text(content, encoding="utf-8")
    pixel = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 4, 4), False)
    pixel.clear_with(200)
    pixel.save(folder / "photo.png")
    return {
        "pdf": pdf(folder / "manual.pdf", PUMP, PUMP),
        "word": word(folder / "report.docx"),
        "excel": excel(folder / "list.xlsx"),
        "powerpoint": powerpoint(folder / "talk.pptx"),
        "csv": folder / "parts.csv",
        "html": folder / "page.html",
        "image": folder / "photo.png",
    }


class Chunk(NamedTuple):
    """A part of an uploaded file, as Reflex passes it on."""

    filename: str
    offset: int
    data: bytes


async def chunks(*files: tuple[str, bytes], size: int = 1000) -> AsyncIterator[Chunk]:
    """Send files in parts, as the browser does."""
    for name, content in files:
        for offset in range(0, max(1, len(content)), size):
            yield Chunk(name, offset, content[offset : offset + size])
