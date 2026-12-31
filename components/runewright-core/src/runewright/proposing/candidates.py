"""Candidates from passages and tables. Pure code, no model."""

import re
from collections import Counter
from itertools import zip_longest

from runic.rag.extraction.units import read_number

from runewright.evidence import Evidence
from runewright.proposing.domain import (
    Column,
    FieldFound,
    Kind,
    Layout,
    Named,
    PassageAnswer,
    TableCandidates,
    TableMapping,
)

BATCH = 50
ATTRIBUTE_ROLES = frozenset({"identifier", "measured_value", "category"})


def norm(kind: str) -> str:
    return " ".join(re.sub(r"[\W_]+", " ", kind.lower()).split())


def _flat(text: str) -> str:
    return re.sub(r"[\s\u00ad-]+", "", text).lower()


def keep_quoted(answer: PassageAnswer, record: Evidence) -> PassageAnswer:
    """Drop every item whose quote does not stand in the passage."""
    whole = _flat(f"{record.section}\n{record.text}")

    def quoted(quote: str) -> bool:
        return bool(_flat(quote)) and _flat(quote) in whole

    return PassageAnswer(
        things=[t for t in answer.things if quoted(t.quote)],
        relations=[r for r in answer.relations if quoted(r.quote)],
    )


def batches(
    records: list[Evidence], size: int = BATCH, most: int | None = None
) -> list[list[Evidence]]:
    """Cut at *most* so many records into batches that each take from all documents."""
    documents: dict[str, list[Evidence]] = {}
    for record in sorted(records, key=lambda r: (r.document_id, r.id)):
        documents.setdefault(record.document_id, []).append(record)
    mixed = [r for turn in zip_longest(*documents.values()) for r in turn if r][:most]
    return [mixed[i : i + size] for i in range(0, len(mixed), size)]


def group_kinds(things: list[Named]) -> dict[str, Kind]:
    """Count the documents, mentions and frequent names of each kind."""
    found: dict[str, list[Named]] = {}
    for thing in things:
        if key := norm(thing[0]):
            found.setdefault(key, []).append(thing)
    kinds = {}
    for key, items in found.items():
        names = Counter(name for _, name, _ in items)
        kinds[key] = Kind(
            documents={document for _, _, document in items},
            mentions=len(items),
            examples=[name for name, _ in names.most_common(4)],
        )
    return kinds


def _values(record: Evidence, layout: Layout, label: str) -> list[str]:
    """Return the values of the column or property *label*, if they can be found."""
    header, rows = record.data["header"], record.data["rows"]
    if layout == "rows_are_things":
        named = [pair for row in rows for pair in zip(header, row, strict=False)]
    else:
        lines = [line for line in [header, *rows] if line]
        # Without titles, the model takes the whole line as the title
        if whole := [x for x in lines if len(x) > 1 and " | ".join(x) == label]:
            return [cell for line in whole for cell in line if cell.strip()]
        named = [(line[0], cell) for line in lines for cell in line[1:]]
    # An empty form only repeats the title
    return [c for name, c in named if name == label and c.strip() and c not in label]


def _field(kind: str, column: Column, record: Evidence, layout: Layout) -> FieldFound:
    values = _values(record, layout, column.label)
    return FieldFound(
        record=record.id,
        kind=kind,
        name=column.name,
        type="number" if column.role == "measured_value" else "text",
        unit=column.unit,
        # As runic reads them later. It drops a value that is not a number.
        only_words=bool(values) and all(read_number(v) is None for v in values),
    )


def _relation(column: Column) -> str:
    return re.sub(r"\W+", "_", column.name).strip("_").upper()


class Candidates:
    def __init__(self) -> None:
        self.things: list[Named] = []
        self.fields: list[FieldFound] = []
        self.links: list[tuple[str, str, str, str]] = []  # kinds, verb and record
        self.found: list[tuple[str, str]] = []  # kind and record

    def common(self, documents: int) -> set[str]:
        kinds = group_kinds(self.things)
        return {k for k, v in kinds.items() if len(v.documents) >= documents}


def table_candidates(record: Evidence, mapping: TableMapping) -> TableCandidates:
    """Turn the mapping of a table into things, attributes and relations."""
    header, rows = record.data["header"], record.data["rows"]
    kind, document = mapping.kind, record.document_id
    if mapping.layout == "other":
        return TableCandidates()
    things: list[Named] = []
    fields: list[FieldFound] = []
    links: dict[tuple[str, str, str, str], None] = {}
    if mapping.layout == "rows_are_things":
        columns = {c.label: c for c in mapping.columns}
        roles = [columns[h].role if h in columns else "note" for h in header]
        key = next((i for i, r in enumerate(roles) if r == "identifier"), None)
        if key is None:
            key = next((i for i, r in enumerate(roles) if r == "name"), None)
        for row in rows:
            if key is not None and row[key]:
                # A number alone says nothing, so the header is part of the name.
                name = row[key]
                if name.isdigit():
                    name = f"{header[key]} {name}"
                things.append((kind, name, document))
            for i, column in enumerate(map(columns.get, header)):
                if column and column.role == "reference" and row[i]:
                    target = column.target_kind or column.name
                    things.append((target, row[i], document))
                    links[(kind, _relation(column), target, document)] = None
        fields = [
            _field(kind, c, record, mapping.layout)
            for c in mapping.columns
            if c.role in ATTRIBUTE_ROLES
        ]
    else:
        if mapping.layout == "columns_are_things":
            things = [(kind, name, document) for name in header[1:] if name]
        for column in mapping.columns:
            if column.role in ATTRIBUTE_ROLES:
                fields.append(_field(kind, column, record, mapping.layout))
            elif column.role == "reference" and column.target_kind:
                links[(kind, _relation(column), column.target_kind, document)] = None
    return TableCandidates(things=things, attributes=fields, links=list(links))
