"""Words that stand together, and tables that are drawn with lines. Pure code."""

from itertools import pairwise

from runewright.base import DomainModel
from runewright.reading.drawings import Grid, Segment

TOUCH = 1.5  # points within which two lines meet
FRAME = 0.8  # a line that spans this share of the page is the frame of the sheet


class Line(DomainModel):
    """A level or upright line: ``at`` is where, ``start`` to ``end`` how long."""

    upright: bool
    at: float
    start: float
    end: float


def line(a: tuple[float, float], b: tuple[float, float]) -> Line | None:
    """Return the line from *a* to *b*, or ``None`` if it is slanted or a dot."""
    (x0, y0), (x1, y1) = a, b
    upright = abs(x1 - x0) < 0.5
    if not upright and abs(y1 - y0) >= 0.5:
        return None
    start, end = sorted((y0, y1) if upright else (x0, x1))
    if end - start < 2:
        return None
    return Line(upright=upright, at=x0 if upright else y0, start=start, end=end)


def _divided(left: Segment, right: Segment, walls: list[Line]) -> bool:
    middle = (right.y0 + right.y1) / 2
    return right.x0 - left.x1 >= right.height or any(
        left.x1 - TOUCH < w.at < right.x0 + TOUCH and w.start <= middle <= w.end
        for w in walls
    )


def segments(words: list[Segment], lines: list[Line]) -> list[Segment]:
    """Join the words of a line unless a wide gap or a drawn line divides them."""
    walls = [x for x in lines if x.upright]
    rows: list[list[Segment]] = []
    for word in sorted(words, key=lambda w: (w.y0, w.x0)):
        if rows and abs(word.y0 - rows[-1][0].y0) < word.height / 2:
            rows[-1].append(word)
        else:
            rows.append([word])
    found: list[Segment] = []
    for row in rows:
        last: Segment | None = None
        for word in sorted(row, key=lambda w: w.x0):
            if last is None:
                last = word
            elif _divided(last, word, walls):
                found.append(last)
                last = word
            else:
                last = Segment(
                    text=f"{last.text} {word.text}",
                    x0=last.x0,
                    y0=min(last.y0, word.y0),
                    x1=word.x1,
                    y1=max(last.y1, word.y1),
                )
        if last:
            found.append(last)
    return found


def _meet(a: Line, b: Line) -> bool:
    return (
        a.start - TOUCH <= b.at <= a.end + TOUCH
        and b.start - TOUCH <= a.at <= b.end + TOUCH
    )


def _joined(lines: list[Line]) -> list[list[Line]]:
    """Group the lines that cross or touch each other."""
    groups: list[list[Line]] = []
    for new in lines:
        linked = [
            g
            for g in groups
            if any(o.upright != new.upright and _meet(o, new) for o in g)
        ]
        groups = [g for g in groups if g not in linked]
        groups.append([new, *(o for g in linked for o in g)])
    return groups


def _places(values: list[float]) -> list[float]:
    found: list[float] = []
    for value in sorted(values):
        if not found or value - found[-1] > TOUCH:
            found.append(value)
    return found


def _grid(lines: list[Line], words: list[Segment]) -> Grid | None:
    xs = _places([x.at for x in lines if x.upright])
    ys = _places([x.at for x in lines if not x.upright])
    if len(xs) < 2 or len(ys) < 2:
        return None
    rows, boxes = [], []
    for top, bottom in pairwise(ys):
        middle = (top + bottom) / 2
        walls = [x.at for x in lines if x.upright and x.start <= middle <= x.end]
        cells: list[list[Segment]] = []
        start = 0
        for i, left in enumerate(xs[:-1]):
            # Without a line on its left, a column belongs to the cell before.
            if i == 0 or any(abs(w - left) <= TOUCH for w in walls):
                start = i
            cells.append([])
            cells[start] += [
                w
                for w in words
                if left <= (w.x0 + w.x1) / 2 < xs[i + 1]
                and top <= (w.y0 + w.y1) / 2 < bottom
            ]
        row = [
            " ".join(w.text for w in sorted(c, key=lambda w: (round(w.y0), w.x0)))
            for c in cells
        ]
        if any(row):
            rows.append(row)
            boxes.append((xs[0], top, xs[-1], bottom))
    return Grid(rows=rows, boxes=boxes) if rows else None


def grids(
    lines: list[Line], words: list[Segment], size: tuple[float, float]
) -> list[Grid]:
    """Return the tables that the lines of a page of *size* draw."""
    width, height = size
    inner = [
        x for x in lines if x.end - x.start < FRAME * (height if x.upright else width)
    ]
    return [g for group in _joined(inner) if (g := _grid(group, words))]
