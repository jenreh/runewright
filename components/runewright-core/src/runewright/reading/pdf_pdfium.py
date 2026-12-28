"""Where the words, tables and lines of a PDF page are, read with pypdfium2.

pypdfium2 finds no tables, so they are built from the lines of the page.
"""

import ctypes
from collections.abc import Callable
from pathlib import Path

import pypdfium2
import pypdfium2.raw as pdfium

from runewright.reading.drawings import MAX_WORDS, MIN_PATHS, Page, Segment
from runewright.reading.grids import Line, grids, line, segments

type Point = tuple[float, float]
type Shown = Callable[[float, float], Point]


def _shown(page: pypdfium2.PdfPage) -> tuple[Shown, tuple[float, float]]:
    """Turn a point of the file into a point of the page as it is shown.

    The file counts from the lower left of the sheet as it is stored. The result
    counts from the upper left of the sheet after its rotation.
    """
    left, bottom, right, top = page.get_bbox()
    width, height = right - left, top - bottom
    rotation = page.get_rotation()

    def turn(x: float, y: float) -> Point:
        u, v = x - left, y - bottom
        match rotation:
            case 90:
                return v, u
            case 180:
                return width - u, v
            case 270:
                return height - v, width - u
        return u, height - v

    return turn, (height, width) if rotation in {90, 270} else (width, height)


def _words(page: pypdfium2.PdfPage, shown: Shown) -> list[Segment]:
    text = page.get_textpage()
    words: list[Segment] = []
    open_word = False
    for i in range(text.count_chars()):
        char = text.get_text_range(i, 1)
        if not char.strip():
            open_word = False
            continue
        left, bottom, right, top = text.get_charbox(i, loose=True)
        (ax, ay), (bx, by) = shown(left, bottom), shown(right, top)
        box = Segment(text=char, x0=min(ax, bx), y0=min(ay, by),
                      x1=max(ax, bx), y1=max(ay, by))  # fmt: skip
        last = words[-1] if open_word else None
        if (
            last
            and abs(box.y0 - last.y0) < box.height / 2
            and -box.height / 2 < box.x0 - last.x1 < box.height / 4
        ):
            words[-1] = Segment(
                text=last.text + char,
                x0=last.x0,
                y0=min(last.y0, box.y0),
                x1=box.x1,
                y1=max(last.y1, box.y1),
            )
        else:
            words.append(box)
        open_word = True
    return words


def _lines_of(
    path: pypdfium2.PdfObject, place: Callable[[float, float], Point]
) -> list:
    """Return the straight lines of one path object."""
    found: list[Line | None] = []
    start = last = (0.0, 0.0)
    x, y = ctypes.c_float(), ctypes.c_float()
    for i in range(pdfium.FPDFPath_CountSegments(path)):
        part = pdfium.FPDFPath_GetPathSegment(path, i)
        pdfium.FPDFPathSegment_GetPoint(part, x, y)
        point = place(x.value, y.value)
        kind = pdfium.FPDFPathSegment_GetType(part)
        if kind == pdfium.FPDF_SEGMENT_MOVETO:
            start = point
        elif kind == pdfium.FPDF_SEGMENT_LINETO:
            found.append(line(last, point))
        if pdfium.FPDFPathSegment_GetClose(part):
            found.append(line(point, start))
        last = point
    return [x for x in found if x]


def _paths(page: pypdfium2.PdfPage, shown: Shown) -> tuple[int, list[Line]]:
    """Return the number of paths and their lines, also from nested forms."""
    count = 0
    lines: list[Line] = []

    def walk(form: pypdfium2.PdfObject | None, outer: list) -> None:
        nonlocal count
        for item in page.get_objects(max_depth=1, form=form):
            # A shading has no matrix, and only forms and paths are needed.
            if item.type not in {pdfium.FPDF_PAGEOBJ_FORM, pdfium.FPDF_PAGEOBJ_PATH}:
                continue
            matrices = [item.get_matrix(), *outer]
            if item.type == pdfium.FPDF_PAGEOBJ_FORM:
                walk(item, matrices)
            else:
                count += 1

                def place(x: float, y: float, chain: list = matrices) -> Point:
                    for matrix in chain:
                        x, y = matrix.on_point(x, y)
                    return shown(x, y)

                lines.extend(_lines_of(item, place))

    walk(None, [])
    return count, lines


def drawing_pages(path: Path) -> list[Page]:
    """Return the pages of *path* that have enough line work to be drawings."""
    pages = []
    with pypdfium2.PdfDocument(path) as document:
        for number, page in enumerate(document, 1):
            shown, size = _shown(page)
            count, lines = _paths(page, shown)
            if count < MIN_PATHS:
                continue
            words = _words(page, shown)
            if len(words) > MAX_WORDS:
                continue
            pages.append(
                Page(
                    number=number,
                    segments=segments(words, lines),
                    grids=grids(lines, words, size),
                    paths=count,
                    words=len(words),
                )
            )
    return pages
