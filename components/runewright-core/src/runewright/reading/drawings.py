"""Title blocks, parts lists and room labels of a drawing page. Pure code.

A drawing is read from the text in the PDF and where it stands. No model is asked.
"""

import re
from typing import Any

from runewright.base import DomainModel
from runewright.evidence import Evidence
from runewright.reading.domain import Block, Box, Note, Table, TitleBlock

ROOM_PATTERN = r"[A-Z]{1,2}-?\d{2,4}[a-z]?|\d{1,2}\.\d{2,3}[a-z]?"
MAX_WORDS = 600  # a page with more running text is no drawing
MIN_PATHS = 5  # lines of a drawing

_LABELS = {
    "drawing_number": (
        "drawing no",
        "drawing number",
        "dwg no",
        "zeichnungsnummer",
        "zeichnungs-nr",
    ),
    "revision": ("revision", "rev", "index"),
    "title": ("title", "benennung"),
    "scale": ("scale", "maßstab"),
    "date": ("date", "datum"),
    "material": ("material", "werkstoff"),
    "building": ("building", "gebäude"),
    "storey": ("floor", "storey", "geschoss"),
}
_AREA = re.compile(r"(\d+(?:[.,]\d+)?)\s*m\s*(?:²|2)")
_POSITION = {"pos", "item", "position"}
_PART = {
    "qty",
    "quantity",
    "menge",
    "anzahl",
    "part",
    "description",
    "benennung",
    "bezeichnung",
}
_REVISION = re.compile(
    r"(?:^|[_\- ])rev(?:ision)?[_\-. ]?([a-z0-9]{1,3})(?=$|[_\- ])", re.IGNORECASE
)


class Segment(DomainModel):
    """Words that stand together, with their place on the page as it is shown."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def height(self) -> float:
        return self.y1 - self.y0


class Grid(DomainModel):
    """A ruled table on a page."""

    rows: list[list[str]]
    boxes: list[Box]  # one for each row, from top to bottom

    def holds(self, s: Segment, row: int) -> bool:
        x0, y0, x1, y1 = self.boxes[row]
        x, y = (s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2
        return x0 <= x <= x1 and y0 <= y <= y1

    @property
    def box(self) -> Box:
        return (*self.boxes[0][:2], *self.boxes[-1][2:])

    def surrounds(self, s: Segment) -> bool:
        x0, y0, x1, y1 = self.box
        return x0 <= (s.x0 + s.x1) / 2 <= x1 and y0 <= (s.y0 + s.y1) / 2 <= y1


class Page(DomainModel):
    number: int
    segments: list[Segment]
    grids: list[Grid]
    paths: int
    words: int


def _label(text: str) -> tuple[str, str] | None:
    """Return the field that *text* names, and its value if it stands there."""
    for field, names in _LABELS.items():
        pattern = rf"(?:{'|'.join(names)})\s*\.?\s*(?::\s*(.*))?"
        if found := re.fullmatch(pattern, text, re.IGNORECASE):
            return field, (found[1] or "").strip()
    return None


def _right_of(label: Segment, segments: list[Segment]) -> list[Segment]:
    return sorted(
        (
            s
            for s in segments
            if abs(s.y0 - label.y0) < label.height / 2 and 0 <= s.x0 - label.x1 < 150
        ),
        key=lambda s: s.x0,
    )


def _below(label: Segment, segments: list[Segment]) -> list[Segment]:
    return sorted(
        (
            s
            for s in segments
            if s.y0 > label.y0 + label.height / 2
            and s.y0 - label.y1 < label.height
            and s.x0 < label.x1
            and s.x1 > label.x0
        ),
        key=lambda s: s.y0,
    )


def _title_block(segments: list[Segment]) -> tuple[dict[str, str], list[Segment]]:
    fields: dict[str, str] = {}
    used: list[Segment] = []
    values = [s for s in segments if not _label(s.text)]
    for segment in segments:
        if not (found := _label(segment.text)) or found[0] in fields:
            continue
        field, value = found
        if not value:
            # In a box the value stands below, in a list it stands beside.
            near = _below(segment, values) or _right_of(segment, values)
            if not near:
                continue
            value = near[0].text
            used.append(near[0])
        fields[field] = value
        used.append(segment)
    return fields, used


def _rooms(
    segments: list[Segment], pattern: str
) -> tuple[list[list[str]], list[Segment]]:
    """Return number, name and area of each room label."""
    rows: list[list[str]] = []
    used: list[Segment] = []
    for number in sorted(segments, key=lambda s: (s.y0, s.x0)):
        if not re.fullmatch(pattern, number.text):
            continue
        label = [number]
        name = area = ""
        for _ in range(2):
            near = _below(label[-1], segments)
            if not near or re.fullmatch(pattern, near[0].text):
                break
            label.append(near[0])
            if found := _AREA.search(near[0].text):
                area = found[1]
            elif not name:
                name = near[0].text
        if name or area:
            rows.append([number.text, name, area])
            used += label
    # Without one area these are more likely tags of parts than rooms.
    if not any(row[2] for row in rows):
        return [], []
    return rows, used


def _parts_list(grid: Grid) -> list[int]:
    """Return the rows of a list of parts in *grid*, the header first.

    The list can touch the title block, so both can be one ruled table. Only the
    rows of the list are returned.
    """

    def heads(row: list[str]) -> bool:
        words = {w for cell in row for w in re.findall(r"\w+", cell.casefold())}
        return bool(words & _POSITION) and bool(words & _PART)

    at = next((i for i, row in enumerate(grid.rows) if heads(row)), None)
    if at is None:
        return []
    header = grid.rows[at]
    number = next(i for i, c in enumerate(header) if c.casefold() in _POSITION)

    def listed(rows: range) -> list[int]:
        """Return the rows that have a position, from the header on."""
        found = []
        for i in rows:
            if not re.fullmatch(r"\d{1,4}\.?", grid.rows[i][number]):
                break
            found.append(i)
        return found

    # Many drawings list the parts from the header upwards.
    rows = listed(range(at + 1, len(grid.rows))) or listed(range(at - 1, -1, -1))
    return [at, *rows] if rows else []


def drawing_blocks(page: Page, room_pattern: str) -> list[Block] | None:
    """Return the blocks of *page*, or ``None`` if it is no drawing."""
    if page.paths < MIN_PATHS or page.words > MAX_WORDS:
        return None
    lists = [(g, rows) for g in page.grids if (rows := _parts_list(g))]
    free = [
        s
        for s in page.segments
        if not any(g.holds(s, i) for g, rows in lists for i in rows)
    ]
    fields, in_title = _title_block(free)
    free = [s for s in free if s not in in_title]
    rooms, in_rooms = _rooms(free, room_pattern)
    if "drawing_number" not in fields and len(rooms) < 2:
        return None

    blocks: list[Block] = []
    if fields:
        blocks.append(TitleBlock(fields=fields, page=page.number))
    assembly = fields.get("title") or fields.get("drawing_number")
    for grid, listed in lists:
        rows = [grid.rows[i] for i in listed]
        # Lines of the title block can cut a column of the list into several.
        kept = [
            i
            for i in range(len(rows[0]))
            if any(r[i] and (not i or r[i] != r[i - 1]) for r in rows)
        ]
        rows = [[r[i] for i in kept] for r in rows]
        if assembly:
            # The column links every position with what the drawing shows.
            rows = [[*rows[0], "Assembly"], *([*r, assembly] for r in rows[1:])]
        blocks.append(Table(rows=rows, page=page.number, kind="parts_list"))
    if rooms:
        header = ["Room", "Name", "Area [m2]"]
        extra = [(k.title(), fields[k]) for k in ("storey", "building") if k in fields]
        rows = [[*row, *(v for _, v in extra)] for row in rooms]
        rows.insert(0, [*header, *(k for k, _ in extra)])
        blocks.append(Table(rows=rows, page=page.number, kind="room_label"))
    rest = [s.text for s in free if s not in in_rooms]
    if rest:
        blocks.append(Note(text="\n".join(rest), page=page.number))
    return blocks


def _plain(number: str) -> str:
    return re.sub(r"\W|_", "", number).casefold()


def _drawing_lists(records: list[Evidence]) -> dict[str, dict[str, str]]:
    """Return the fields by drawing number from tables that list drawings."""
    listed: dict[str, dict[str, str]] = {}
    for record in records:
        if record.kind != "table":
            continue
        columns = {
            found[0]: i
            for i, header in enumerate(record.data["header"])
            if (found := _label(header))
        }
        if (at := columns.get("drawing_number")) is None:
            continue
        for row in record.data["rows"]:
            if row[at]:
                values = {k: row[i] for k, i in columns.items() if row[i]}
                listed[_plain(row[at])] = values
    return listed


def _second_source(
    field: str, value: str, stem: str, listed: dict[str, str]
) -> dict[str, str]:
    """Compare one value with what the file name and a drawing list say."""
    others: list[tuple[str, str]] = []
    if field == "drawing_number" and _plain(value) in _plain(stem):
        others.append(("file name", value))
    if field == "revision" and (found := _REVISION.search(stem)):
        others.append(("file name", found[1]))
    if field in listed:
        others.append(("drawing list", listed[field]))
    same = _plain if field == "drawing_number" else str.casefold
    wrong = [(s, o) for s, o in others if same(o) != same(value)]
    if wrong:
        source, other = wrong[0]
        return {"value": value, "state": "conflict", "source": source, "other": other}
    if others:
        return {"value": value, "state": "confirmed", "source": others[0][0]}
    return {"value": value, "state": "open"}


def check_title_blocks(
    records: list[Evidence], names: dict[str, str]
) -> tuple[list[Evidence], list[str]]:
    """Give each title block value a second source, and say what a person decides.

    *names* holds the file name of each document without its ending.
    """
    lists = _drawing_lists(records)
    checked: list[Evidence] = []
    review: list[str] = []
    for record in records:
        if record.kind != "title_block":
            checked.append(record)
            continue
        values = {k: v["value"] for k, v in record.data["fields"].items()}
        listed = lists.get(_plain(values.get("drawing_number", "")), {})
        stem = names[record.document_id]
        fields: dict[str, Any] = {
            k: _second_source(k, v, stem, listed) for k, v in values.items()
        }
        states = {f["state"] for f in fields.values()}
        state = "conflict" if "conflict" in states else "open"
        if states == {"confirmed"}:
            state = "confirmed"
        for name, f in fields.items():
            if f["state"] == "conflict":
                review.append(
                    f"conflict: {record.document_id}, {name}: title block "
                    f"{f['value']}, {f['source']} {f['other']}"
                )
        if unsure := sorted(k for k, f in fields.items() if f["state"] == "open"):
            review.append(
                f"{record.document_id}: not confirmed by a second source: "
                f"{', '.join(unsure)}"
            )
        data = {"fields": fields}
        checked.append(record.model_copy(update={"data": data, "checked": state}))
    return checked, review
