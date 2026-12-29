"""Where the words, tables and lines of a PDF page are, read with pypdfium2.

pypdfium2 finds no tables, so they are built from the lines of the page.
"""

import ctypes
import math
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple

import pypdfium2
import pypdfium2.raw as pdfium

from runewright.reading.domain import Box, Figure
from runewright.reading.drawings import MAX_WORDS, MIN_PATHS, Grid, Page, Segment
from runewright.reading.figures import Mark, figures, picture
from runewright.reading.grids import (
    TOUCH,
    Line,
    grids,
    line,
    segments,
    tables,
    without_frame,
)

type Point = tuple[float, float]
type Shown = Callable[[float, float], Point]
type Part = str | Grid | Figure

_DRAWN = {
    pdfium.FPDF_PAGEOBJ_FORM,
    pdfium.FPDF_PAGEOBJ_PATH,
    pdfium.FPDF_PAGEOBJ_IMAGE,
}


def _shown(page: pypdfium2.PdfPage, rotation: int) -> tuple[Shown, tuple[float, float]]:
    """Turn a point of the file into a point of the page after *rotation*.

    The file counts from the lower left of the sheet as it is stored. The result
    counts from the upper left of the sheet after its rotation.
    """
    left, bottom, right, top = page.get_bbox()
    width, height = right - left, top - bottom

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


def _characters(page: pypdfium2.PdfPage, shown: Shown) -> list[Segment]:
    """Return each character with its place. A space has none, so it is all 0."""
    text = page.get_textpage()
    found = []
    for i in range(text.count_chars()):
        char = text.get_text_range(i, 1)
        if not char.strip():
            found.append(Segment(text=char, x0=0, y0=0, x1=0, y1=0))
            continue
        left, bottom, right, top = text.get_charbox(i, loose=True)
        (ax, ay), (bx, by) = shown(left, bottom), shown(right, top)
        found.append(
            Segment(
                text=char,
                x0=min(ax, bx),
                y0=min(ay, by),
                x1=max(ax, bx),
                y1=max(ay, by),
            )
        )
    return found


def _words(characters: list[Segment]) -> list[Segment]:
    words: list[Segment] = []
    open_word = False
    for box in characters:
        if not box.text.strip():
            open_word = False
            continue
        last = words[-1] if open_word else None
        if (
            last
            and abs(box.y0 - last.y0) < box.height / 2
            and -box.height / 2 < box.x0 - last.x1 < box.height / 4
        ):
            words[-1] = Segment(
                text=last.text + box.text,
                x0=last.x0,
                y0=min(last.y0, box.y0),
                x1=box.x1,
                y1=max(last.y1, box.y1),
            )
        else:
            words.append(box)
        open_word = True
    return words


class _Drawn(NamedTuple):
    """What a page shows beside its text."""

    paths: int
    lines: list[Line]
    marks: list[Mark]


def _visible(item: pypdfium2.PdfObject, place: Shown, size: Point) -> Box:
    """Return the area in which the page shows *item*. It hides the rest."""
    area = (0.0, 0.0, *size)
    clip = pdfium.FPDFPageObj_GetClipPath(item)
    x, y = ctypes.c_float(), ctypes.c_float()
    for i in range(pdfium.FPDFClipPath_CountPaths(clip)):
        points = []
        for j in range(pdfium.FPDFClipPath_CountPathSegments(clip, i)):
            part = pdfium.FPDFClipPath_GetPathSegment(clip, i, j)
            pdfium.FPDFPathSegment_GetPoint(part, x, y)
            points.append(place(x.value, y.value))
        if points:
            area = _common(area, _around(points))
    return area


def _around(points: list[Point]) -> Box:
    xs, ys = [x for x, _ in points], [y for _, y in points]
    return min(xs), min(ys), max(xs), max(ys)


def _common(a: Box, b: Box) -> Box:
    return max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])


def _path(
    path: pypdfium2.PdfObject, place: Shown
) -> tuple[list[Line], int, list[Point]]:
    """Return the level and upright lines, the number of other strokes and their ends."""
    found: list[Line] = []
    strokes = 0
    ends: list[Point] = []

    def add(a: Point, b: Point, *, is_curve: bool = False) -> None:
        nonlocal strokes
        if not is_curve and (straight := line(a, b)):
            found.append(straight)
        else:
            strokes += 1
            ends.extend((a, b))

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
            add(last, point)
        else:
            add(last, point, is_curve=True)
        if pdfium.FPDFPathSegment_GetClose(part) and point != start:
            add(point, start)
        last = point
    return found, strokes, ends


def _drawn(page: pypdfium2.PdfPage, shown: Shown, size: Point) -> _Drawn:
    """Return the lines and pictures of the page, also from nested forms."""
    paths = 0
    lines: list[Line] = []
    marks: list[Mark] = []

    def placed(chain: list[pypdfium2.PdfMatrix]) -> Shown:
        def place(x: float, y: float) -> Point:
            for matrix in chain:
                x, y = matrix.on_point(x, y)
            return shown(x, y)

        return place

    def walk(form: pypdfium2.PdfObject | None, outer: list) -> None:
        nonlocal paths
        for item in page.get_objects(max_depth=1, form=form):
            if item.type not in _DRAWN:  # a shading has no matrix
                continue
            chain = [item.get_matrix(), *outer]
            if item.type == pdfium.FPDF_PAGEOBJ_FORM:
                walk(item, chain)
                continue
            place, area = placed(chain), _visible(item, placed(outer), size)
            if item.type == pdfium.FPDF_PAGEOBJ_IMAGE:
                corners = [place(x, y) for x in (0, 1) for y in (0, 1)]
                x0, y0, x1, y1 = _common(area, _around(corners))
                if x0 < x1 and y0 < y1:
                    marks.append(picture(x0, y0, x1, y1))
                continue
            paths += 1
            found, strokes, ends = _path(item, place)
            lines.extend(part for x in found if (part := x.within(area)))
            if strokes:
                x0, y0, x1, y1 = _common(area, _around(ends))
                if x0 < x1 and y0 < y1:
                    marks.append(Mark(x0=x0, y0=y0, x1=x1, y1=y1, strokes=strokes))

    walk(None, [])
    return _Drawn(paths, lines, marks)


def _reading_rotation(page: pypdfium2.PdfPage) -> int:
    """Return the rotation of the page after which most of its text is level."""
    text = page.get_textpage()
    angles = Counter(
        round(math.degrees(pdfium.FPDFText_GetCharAngle(text, i)) / 90) % 4 * 90
        for i in range(0, text.count_chars(), 5)
    )
    return -angles.most_common(1)[0][0] % 360 if angles else page.get_rotation()


class Sheet:
    """One page of a PDF, turned so that its text can be read."""

    def __init__(self, number: int, page: pypdfium2.PdfPage) -> None:
        self.number = number
        self._text = page.get_textpage().get_text_bounded()
        shown, self._size = _shown(page, _reading_rotation(page))
        self._drawn = _drawn(page, shown, self._size)
        is_plain = not self._drawn.lines and not self._drawn.marks
        self._characters = [] if is_plain else _characters(page, shown)
        self._words = _words(self._characters)

    def drawing(self) -> Page | None:
        """Return the page if it has enough line work to be a drawing."""
        paths, lines, _ = self._drawn
        if paths < MIN_PATHS or len(self._words) > MAX_WORDS:
            return None
        return Page(
            number=self.number,
            segments=segments(self._words, lines),
            grids=grids(without_frame(lines, self._size), self._words),
            paths=paths,
            words=len(self._words),
        )

    def parts(self) -> list[Part]:
        """Return the lines of text, the tables and the figures in their order."""
        _, lines, marks = self._drawn
        found = tables(lines, self._words)
        if not found and not marks:
            texts = (text.strip() for text in self._text.splitlines())
            return [text for text in texts if text]
        placed = self._placed(found)
        texts = [part for part in placed if isinstance(part, Segment)]
        parts: list[Part] = [p.text if isinstance(p, Segment) else p for p in placed]
        ends = [p.y1 if isinstance(p, Segment) else p.box[3] for p in placed]
        for figure in reversed(figures(self._marks_outside(found), texts, self._size)):
            # It follows the last part above it.
            above = [i for i, end in enumerate(ends) if end <= figure.bbox[1] + TOUCH]
            parts.insert(max(above, default=-1) + 1, figure)
        return parts

    def _marks_outside(self, grids: list[Grid]) -> list[Mark]:
        """Return everything drawn that does not belong to a table."""
        found = [
            Mark(x0=x0, y0=y0, x1=x1, y1=y1)
            for x0, y0, x1, y1 in (line.box for line in self._drawn.lines)
        ]
        return [
            mark
            for mark in (*self._drawn.marks, *found)
            if not any(grid.surrounds(mark) for grid in grids)
        ]

    def _placed(self, grids: list[Grid]) -> list[Segment | Grid]:
        """Return the lines of text and the tables, in the order of the file."""
        found: list[Segment | Grid] = []
        line: list[Segment] = []
        waiting = dict(enumerate(grids))

        def close() -> None:
            if visible := [c for c in line if c.text.strip()]:
                x0, y0 = min(c.x0 for c in visible), min(c.y0 for c in visible)
                x1, y1 = max(c.x1 for c in visible), max(c.y1 for c in visible)
                text = "".join(c.text for c in line).strip()
                found.append(Segment(text=text, x0=x0, y0=y0, x1=x1, y1=y1))
            line.clear()

        for char in self._characters:
            number = next((i for i, g in enumerate(grids) if g.surrounds(char)), None)
            if number is None and char.text not in "\r\n":
                line.append(char)
                continue
            close()
            if number in waiting:
                found.append(waiting.pop(number))
        close()
        return found


def sheets(path: Path) -> Iterator[Sheet]:
    """Read the pages of *path*, one after the other."""
    with pypdfium2.PdfDocument(path) as document:
        for number, page in enumerate(document, 1):
            yield Sheet(number, page)


def drawing_pages(path: Path) -> list[Page]:
    """Return the pages of *path* that have enough line work to be drawings."""
    return [page for sheet in sheets(path) if (page := sheet.drawing())]
