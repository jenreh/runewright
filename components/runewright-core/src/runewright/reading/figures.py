"""Pictures, charts and drawings between the text of a page. Pure code."""

import re

from runewright.reading.domain import Box, Figure
from runewright.reading.drawings import Segment
from runewright.reading.grids import Groups

NEAR = 12  # points, marks that are this close belong to the same figure
SMALLEST = 50  # points, for both sides. A smaller picture is an icon.
FEWEST_STROKES = 40  # a drawing with less and no caption is a frame or an arrow
WHOLE_PAGE = 0.9  # a picture that covers this share is a scan or a background
CAPTION_GAP = 40  # points between a figure and its caption

_CAPTION = re.compile(r"(?:Abbildung|Abb\.|Bild|Figure|Fig\.)\s*\d", re.IGNORECASE)


class Mark(Segment):
    """A picture, a line, or the slanted and curved strokes of one path."""

    text: str = ""
    strokes: int = 0  # slanted or curved


def picture(x0: float, y0: float, x1: float, y1: float) -> Mark:
    """Return the mark of a picture. An icon alone makes no figure."""
    is_icon = max(x1 - x0, y1 - y0) < SMALLEST
    return Mark(x0=x0, y0=y0, x1=x1, y1=y1, strokes=1 if is_icon else FEWEST_STROKES)


def _covers(mark: Mark, size: tuple[float, float]) -> bool:
    width, height = size
    return (
        mark.x1 - mark.x0 >= WHOLE_PAGE * width
        and mark.y1 - mark.y0 >= WHOLE_PAGE * height
    )


def _together(marks: list[Mark]) -> list[list[Mark]]:
    """Group the marks that are close to each other."""
    groups = Groups()
    for number, mark in enumerate(marks):
        # Two marks are close if they touch the same field of a coarse grid.
        for x in range(int(mark.x0 // NEAR), int(mark.x1 // NEAR) + 2):
            for y in range(int(mark.y0 // NEAR), int(mark.y1 // NEAR) + 2):
                groups.join((x, y), number)
    found: dict = {}
    for number, mark in enumerate(marks):
        found.setdefault(groups.of(number), []).append(mark)
    return list(found.values())


def figures(
    marks: list[Mark], lines: list[Segment], size: tuple[float, float]
) -> list[Figure]:
    """Return the figures of a page from top to bottom, with a caption of *lines*."""
    found = []
    for group in _together([m for m in marks if not _covers(m, size)]):
        drawn = [m for m in group if m.strokes]
        if not drawn or not _is_large(box := _around(group)):
            continue
        caption = _caption(box, lines)
        # Lines alone, as around a warning, do not make an icon a figure.
        strokes = sum(m.strokes for m in drawn)
        if caption or (strokes >= FEWEST_STROKES and _is_large(_around(drawn))):
            found.append(Figure(text=caption, bbox=box))
    return sorted(found, key=lambda figure: figure.bbox[1])


def _around(marks: list[Mark]) -> Box:
    return (
        round(min(m.x0 for m in marks)),
        round(min(m.y0 for m in marks)),
        round(max(m.x1 for m in marks)),
        round(max(m.y1 for m in marks)),
    )


def _is_large(box: Box) -> bool:
    x0, y0, x1, y1 = box
    return min(x1 - x0, y1 - y0) >= SMALLEST


def _caption(box: Box, lines: list[Segment]) -> str:
    """Return the closest caption above or below *box*."""
    x0, y0, x1, y1 = box

    def gap(line: Segment) -> float:
        return max(line.y0 - y1, y0 - line.y1)

    captions = [
        line
        for line in lines
        if _CAPTION.match(line.text)
        and line.x0 < x1
        and line.x1 > x0
        and gap(line) < CAPTION_GAP
    ]
    return min(captions, key=gap).text if captions else ""
