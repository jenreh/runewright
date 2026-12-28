"""Tables: join continued ones, find the header and describe each column."""

import re

from runewright.base import DomainModel
from runewright.reading.domain import Block, Table

SAMPLES = 5
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{4}")
# A number with an optional sign and a short unit, e.g. "1.200,5 kg" or "< 24 V".
_NUMBER = re.compile(
    r"[<>≤≥±~]?\s*[+-]?\d+(?:[.,]\d+)*\s*(?P<unit>[^\d\s.,][^\d]{0,7})?"
)
_UNIT_IN_HEADER = re.compile(r"[\[(]([^\])\d]{1,8})[\])]\s*$")


class ColumnProfile(DomainModel):
    name: str
    type: str  # number, date or text
    samples: list[str]
    distinct: float  # share of different values among the filled cells
    empty: float  # share of empty cells
    units: list[str]
    same_values: list[str] = []  # other columns that hold the same values


class ProfiledTable(DomainModel):
    header: list[str]
    rows: list[list[str]]
    caption: str
    columns: list[ColumnProfile]
    titles: int = 0  # rows above the header
    headed: bool = True  # False if the columns are only numbered


def join_continued(blocks: list[Block]) -> list[Block]:
    """Join tables that follow each other and have the same header.

    A table with a caption of its own is another one.
    """
    joined: list[Block] = []
    for block in blocks:
        last = joined[-1] if joined else None
        if (
            isinstance(block, Table)
            and isinstance(last, Table)
            and block.rows[:1] == last.rows[:1]
            and block.caption in {"", last.caption}
        ):
            rows = [*last.rows, *block.rows[1:]]
            pages = last.pages or [last.page]
            if block.page not in pages:
                pages = [*pages, block.page]
            joined[-1] = last.model_copy(update={"rows": rows, "pages": pages})
        else:
            joined.append(block)
    return joined


def _is_value(cell: str) -> bool:
    return bool(_DATE.fullmatch(cell) or _NUMBER.fullmatch(cell))


def _column(name: str, cells: list[str]) -> ColumnProfile:
    filled = [c for c in cells if c]
    different = list(dict.fromkeys(filled))
    kind = "text"
    if filled and all(_DATE.fullmatch(c) for c in filled):
        kind = "date"
    elif filled and all(_NUMBER.fullmatch(c) for c in filled):
        kind = "number"
    units = []
    if found := _UNIT_IN_HEADER.search(name):
        units.append(found[1].strip())
    if kind == "number":
        matches = [_NUMBER.fullmatch(c) for c in filled]
        units += [m["unit"].strip() for m in matches if m and m["unit"]]
    return ColumnProfile(
        name=name,
        type=kind,
        samples=different[:SAMPLES],
        distinct=len(different) / len(filled) if filled else 0.0,
        empty=1 - len(filled) / len(cells) if cells else 0.0,
        units=list(dict.fromkeys(units)),
    )


def profile(rows: list[list[str]], caption: str = "") -> ProfiledTable:
    """Return the header, the rows and a profile of each column."""
    width = max(map(len, rows), default=0)
    rows = [[c.strip() for c in r] + [""] * (width - len(r)) for r in rows]
    titles = []
    # A row above the header that holds one text only is a title.
    while width > 1 and len(rows) > 1 and len({c for c in rows[0] if c}) == 1:
        titles.append(next(c for c in rows.pop(0) if c))
    caption = " ".join([*([caption] if caption else []), *titles])
    headed = True
    if rows and not any(_is_value(c) for c in rows[0]):
        header, rows = rows[0], rows[1:]
    else:
        headed = False
        header = [f"column {i}" for i in range(1, width + 1)]
    return ProfiledTable(
        header=header,
        rows=rows,
        caption=caption,
        columns=[_column(name, [r[i] for r in rows]) for i, name in enumerate(header)],
        titles=len(titles),
        headed=headed,
    )
