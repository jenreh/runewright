"""Words that stand together, and tables that are drawn with lines. Pure code."""

import re
from bisect import bisect_left, bisect_right
from collections.abc import Hashable, Iterable
from itertools import pairwise, product

from runewright.base import DomainModel
from runewright.reading.domain import Box
from runewright.reading.drawings import Grid, Segment

TOUCH = 1.5  # points within which two lines meet
FRAME = 0.8  # a line that spans this share of a drawing is the frame of the sheet
SHORTEST = 4  # points, a shorter line is a part of a picture
MOST_COLUMNS = 60  # more of them are a picture
LARGEST_ROW = 60  # points, for a row without edges
MOST_LOOSE = 0.05  # of the ends of lines, more of them are a drawing
MOST_CUT = 0.2  # of the words, more of them on a line are names in a chart


type Fields = dict[tuple[int, int], list[Segment]]
"""The words in each field of a grid, by the numbers of its row and column."""


class Line(DomainModel):
    """A level or upright line: ``at`` is where, ``start`` to ``end`` how long."""

    upright: bool
    at: float
    start: float
    end: float

    def within(self, box: Box) -> Line | None:
        """Return the part of the line in *box*, or ``None`` if there is none."""
        x0, y0, x1, y1 = box
        low, high, first, last = (x0, x1, y0, y1) if self.upright else (y0, y1, x0, x1)
        start, end = max(self.start, first), min(self.end, last)
        if not low - TOUCH <= self.at <= high + TOUCH or end - start < 2:
            return None
        return Line(upright=self.upright, at=self.at, start=start, end=end)

    @property
    def box(self) -> Box:
        if self.upright:
            return self.at, self.start, self.at, self.end
        return self.start, self.at, self.end, self.at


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


def _places(values: Iterable[float]) -> list[float]:
    found: list[float] = []
    for value in sorted(values):
        if not found or value - found[-1] > TOUCH:
            found.append(value)
    return found


def _whole(lines: list[Line]) -> list[Line]:
    """Put lines together that are drawn in pieces, as the edges of single cells."""
    found: list[Line] = []
    for upright in (False, True):
        same = [x for x in lines if x.upright == upright]
        places = _places(x.at for x in same)
        rows: list[list[Line]] = [[] for _ in places]
        for x in same:
            rows[bisect_right(places, x.at) - 1].append(x)
        for at, row in zip(places, rows, strict=True):
            row.sort(key=lambda x: x.start)
            start, end = row[0].start, row[0].end
            for x in row[1:]:
                if x.start > end + TOUCH:
                    found.append(Line(upright=upright, at=at, start=start, end=end))
                    start, end = x.start, x.end
                end = max(end, x.end)
            found.append(Line(upright=upright, at=at, start=start, end=end))
    return [x for x in found if x.end - x.start >= SHORTEST]


def _joined(lines: list[Line]) -> list[list[Line]]:
    """Group the lines that cross or touch each other."""
    levels = sorted((x for x in lines if not x.upright), key=lambda x: x.at)
    places = [x.at for x in levels]
    groups = Groups()
    for n, x in enumerate(x for x in lines if x.upright):
        first = bisect_left(places, x.start - TOUCH)
        for i in range(first, bisect_right(places, x.end + TOUCH)):
            if levels[i].start - TOUCH <= x.at <= levels[i].end + TOUCH:
                groups.join(("upright", n), ("level", i))
    found: dict[Hashable, list[Line]] = {}
    for n, x in enumerate(x for x in lines if x.upright):
        found.setdefault(groups.of(("upright", n)), []).append(x)
    for i, x in enumerate(levels):
        found.setdefault(groups.of(("level", i)), []).append(x)
    return list(found.values())


class Groups:
    """Things that belong together because something joins them."""

    def __init__(self) -> None:
        self._above: dict[Hashable, Hashable] = {}

    def of(self, thing: Hashable) -> Hashable:
        while (above := self._above.get(thing, thing)) != thing:
            self._above[thing] = self._above.get(above, above)
            thing = above
        return thing

    def join(self, one: Hashable, other: Hashable) -> None:
        self._above[self.of(other)] = self.of(one)


def _stacked(groups: list[list[Line]], words: list[Segment]) -> list[list[Line]]:
    """Join the parts of a table in which only every second row has edges."""
    found: list[list[Line]] = []
    last: dict[tuple[int, int], int] = {}  # the lowest part of each width
    parts = [(_extent(group), group) for group in groups]
    for (x0, y0, x1, _), group in sorted(parts, key=lambda part: part[0][1]):
        sides = round(x0 / TOUCH / 2), round(x1 / TOUCH / 2)
        above = last.get(sides)
        if above is not None and _goes_on(found[above], y0, words):
            found[above] += group
            continue
        last[sides] = len(found)
        found.append(list(group))
    return found


def _extent(lines: list[Line]) -> tuple[float, float, float, float]:
    xs = [v for x in lines for v in ((x.at,) if x.upright else (x.start, x.end))]
    ys = [v for x in lines for v in ((x.start, x.end) if x.upright else (x.at,))]
    return min(xs), min(ys), max(xs), max(ys)


def _goes_on(above: list[Line], top: float, words: list[Segment]) -> bool:
    """Whether the text from *above* to *top* stands in the columns of the table."""
    x0, _, x1, bottom = _extent(above)
    if not 0 < top - bottom <= LARGEST_ROW:
        return False
    row = [
        w for w in words if x0 <= _middle(w)[0] <= x1 and bottom <= _middle(w)[1] <= top
    ]
    edges = _places(x.at for x in above if x.upright)
    return bool(row) and bool(_open_edges(row, edges))


def _between(edges: list[float], value: float) -> int | None:
    """Return the number of the row or column in which *value* is."""
    place = bisect_right(edges, value) - 1
    return place if 0 <= place < len(edges) - 1 else None


def _middle(word: Segment) -> tuple[float, float]:
    return (word.x0 + word.x1) / 2, (word.y0 + word.y1) / 2


def _walls(lines: list[Line], across: list[float], along: list[float]) -> set:
    """Return which edges of the cells are drawn, as (number of edge, cell beside)."""
    middles = [(a + b) / 2 for a, b in pairwise(along)]
    return {
        (bisect_right(across, x.at + TOUCH) - 1, i)
        for x in lines
        for i in range(bisect_left(middles, x.start), bisect_right(middles, x.end))
    }


def _open_edges(words: list[Segment], edges: list[float]) -> set[int]:
    """Return the edges that the text of a row keeps although nobody drew them.

    Often only every second row has edges. Without this the other rows would be one
    cell over all columns.
    """
    parts = segments(words, [])
    free = {
        i for i, edge in enumerate(edges) if not any(p.x0 < edge < p.x1 for p in parts)
    }
    divided = any(
        any(p.x1 <= edges[i] for p in parts) and any(p.x0 >= edges[i] for p in parts)
        for i in free
    )
    return free if divided else set()


def _text(words: list[Segment]) -> str:
    """Return the words of a cell in the order of reading."""
    rows: list[list[Segment]] = []
    for word in sorted(words, key=lambda w: w.y0 + w.y1):
        if rows and _middle(word)[1] - _middle(rows[-1][0])[1] < word.height / 2:
            rows[-1].append(word)
        else:
            rows.append([word])
    lines = [" ".join(w.text for w in sorted(r, key=lambda w: w.x0)) for r in rows]
    return whole_words("\n".join(lines))


def whole_words(text: str) -> str:
    """Return *text* in one line. A word that a line divided is put together again.

    pdfium writes U+0002 or U+FFFE for a hyphen at the end of a line, and no new line.
    """
    text = re.sub(r"[\x02\ufffe]\s*(?=[a-zäöüß])", "", text)
    text = re.sub(r"[\x02\ufffe]\s*", "-", text)
    return " ".join(re.sub(r"(\w)[-\u00ad]\n(?=[a-zäöüß])", r"\1", text).split())


def _cells(
    lines: list[Line], xs: list[float], ys: list[float], inside: Fields
) -> Groups:
    """Join the fields of a grid that no line divides."""
    rows, columns = range(len(ys) - 1), range(len(xs) - 1)
    beside = _walls([x for x in lines if x.upright], xs, ys)
    below = _walls([x for x in lines if not x.upright], ys, xs)
    cells = Groups()
    for row in rows:
        start = 0
        for column in columns:
            if column + 1 in columns and (column + 1, row) not in beside:
                continue
            run = [
                w for c in range(start, column + 1) for w in inside.get((row, c), [])
            ]
            kept = _open_edges(run, xs[start + 1 : column + 1])
            for i, c in enumerate(range(start, column)):
                if i not in kept:
                    cells.join((row, c), (row, c + 1))
            start = column + 1
        for column in columns:
            if row and (row, column) not in below:
                cells.join((row - 1, column), (row, column))
    return cells


def _grid(lines: list[Line], words: list[Segment]) -> Grid | None:
    uprights = [x for x in lines if x.upright]
    levels = [x for x in lines if not x.upright]
    if not uprights or not levels:
        return None
    # Many tables have no line at their sides, so the level lines say how wide they are.
    ends = [min(x.start for x in levels), max(x.end for x in levels)]
    xs = _places([*(x.at for x in uprights), *ends])
    ends = [min(x.start for x in uprights), max(x.end for x in uprights)]
    ys = _places([*(x.at for x in levels), *ends])
    if not 2 < len(xs) <= MOST_COLUMNS or len(ys) < 3:
        return None
    inside: Fields = {}
    for word in words:
        x, y = _middle(word)
        row, column = _between(ys, y), _between(xs, x)
        if row is not None and column is not None:
            inside.setdefault((row, column), []).append(word)

    cells = _cells(lines, xs, ys, inside)
    held: dict[Hashable, list[Segment]] = {}
    for place, found in inside.items():
        held.setdefault(cells.of(place), []).extend(found)
    texts = {cell: _text(found) for cell, found in held.items()}
    # A row or column counts if a cell with text begins there. Between double lines
    # none does.
    first: dict[Hashable, tuple[int, int]] = {}
    for row, column in product(range(len(ys) - 1), range(len(xs) - 1)):
        if (cell := cells.of((row, column))) in texts:
            y, x = first.get(cell, (row, column))
            first[cell] = min(y, row), min(x, column)
    shown_rows = sorted({y for y, _ in first.values()})
    shown_columns = sorted({x for _, x in first.values()})
    table = [
        [texts.get(cells.of((r, c)), "") for c in shown_columns] for r in shown_rows
    ]
    several = sum(
        len({cells.of((r, c)) for c in shown_columns} & texts.keys()) > 1
        for r in shown_rows
    )
    if several < 2:
        return None  # a box, a frame or the lines of a chart
    tops = [ys[0], *(ys[r] for r in shown_rows[1:]), ys[-1]]
    boxes = [(xs[0], top, xs[-1], bottom) for top, bottom in pairwise(tops)]
    return Grid(rows=table, boxes=boxes)


def _is_picture(lines: list[Line], words: list[Segment]) -> bool:
    """Whether *lines* are a drawing or a chart.

    The lines of a table end at its sides or at another line, and they cut no words.
    """
    x0, y0, x1, y1 = _extent(lines)
    uprights = [x for x in lines if x.upright]
    levels = [x for x in lines if not x.upright]
    loose = 0
    for x in lines:
        sides = (y0, y1) if x.upright else (x0, x1)
        places = [
            o.at
            for o in (levels if x.upright else uprights)
            if o.start - 2 * TOUCH <= x.at <= o.end + 2 * TOUCH
        ]
        loose += sum(
            all(abs(end - place) >= 2 * TOUCH for place in (*sides, *places))
            for end in (x.start, x.end)
        )
    if loose > MOST_LOOSE * 2 * len(lines):
        return True
    inside = [
        w for w in words if x0 <= _middle(w)[0] <= x1 and y0 <= _middle(w)[1] <= y1
    ]
    cut = sum(
        any(
            w.x0 + 1 < x.at < w.x1 - 1 and x.start < _middle(w)[1] < x.end
            for x in uprights
        )
        for w in inside
    )
    return cut > MOST_CUT * len(inside)


def grids(lines: list[Line], words: list[Segment]) -> list[Grid]:
    """Return all grids that *lines* draw, from top to bottom."""
    return _grids(_stacked(_joined(_whole(lines)), words), words)


def tables(lines: list[Line], words: list[Segment]) -> list[Grid]:
    """Return the grids that are tables, so no charts and no drawings."""
    groups = _stacked(_joined(_whole(lines)), words)
    return _grids([g for g in groups if not _is_picture(g, words)], words)


def _grids(groups: list[list[Line]], words: list[Segment]) -> list[Grid]:
    found = [grid for group in groups if (grid := _grid(group, words))]
    return sorted(found, key=lambda grid: grid.boxes[0][1])


def without_frame(lines: list[Line], size: tuple[float, float]) -> list[Line]:
    """Leave out the lines that go around the whole sheet of a drawing."""
    width, height = size
    return [
        x for x in lines if x.end - x.start < FRAME * (height if x.upright else width)
    ]
