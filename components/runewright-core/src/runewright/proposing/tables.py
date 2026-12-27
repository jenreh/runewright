"""Turn confirmed table mappings into the form that runic reads. Pure code."""

from typing import Any

from runewright.evidence import Evidence
from runewright.ontology import Ontology
from runewright.proposing.assemble import field_name
from runewright.proposing.domain import Column, TableMapping

_LAYOUTS = {"rows_are_things": "rows", "columns_are_things": "columns"}


def _clean(header: str) -> str:
    return " ".join(header.split())


def _name_column(mapping: TableMapping, header: list[str]) -> str:
    """Return the header of the column that names the things."""
    if mapping.layout == "columns_are_things":
        return header[0]
    for role in ("identifier", "name"):
        for column in mapping.columns:
            if column.role == role and column.label in header:
                return column.label
    return ""


def _rule(
    column: Column, mapping: TableMapping, ontology: Ontology
) -> dict[str, str] | None:
    types = {t.name: t for t in ontology.types}
    if column.role == "reference":
        target = mapping.targets.get(column.label, "")
        ends = {(mapping.type, target), (target, mapping.type)}
        names = [r.name for r in ontology.relations if ends & set(r.pairs)]
        # With two relations between the types, only a person knows which one.
        return {"relation": names[0], "type": target} if len(names) == 1 else None
    attribute = field_name(column.name, mapping.type)
    if attribute in {a.name for a in types[mapping.type].attributes}:
        return {"attribute": attribute}
    return None


def runic_tables(
    ontology: Ontology, records: list[Evidence], mappings: list[TableMapping]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the mappings for runic and a note for each thing that is left out."""
    by_id = {r.id: r for r in records}
    types = {t.name for t in ontology.types}
    tables: list[dict[str, Any]] = []
    notes: list[str] = []
    for mapping in mappings:
        where = f"table of {mapping.document}"
        record = by_id.get(mapping.record)
        data = record.data if record else {}
        layout = _LAYOUTS.get(mapping.layout)
        if not mapping.confirmed:
            notes.append(f"{where}: left out, its mapping is not confirmed")
        elif "header_row" not in data:
            notes.append(f"{where}: left out, runic reads only CSV and Excel tables")
        elif not layout or (layout == "columns" and data["header_row"] != 1):
            notes.append(f"{where}: left out, runic does not read this layout")
        elif not mapping.type:
            notes.append(f"{where}: left out, set 'type' in tables.yaml")
        elif mapping.type not in types:
            notes.append(f"{where}: left out, there is no type {mapping.type!r}")
        elif not (name := _name_column(mapping, data["header"])):
            notes.append(f"{where}: left out, no column names the things")
        else:
            columns: dict[str, dict[str, str]] = {}
            for column in mapping.columns:
                listed = layout == "columns" or column.label in data["header"]
                first = layout == "columns" and column.label == data["header"][0]
                if first or not listed or not column.label:
                    continue
                if rule := _rule(column, mapping, ontology):
                    columns[_clean(column.label)] = rule
                elif column.label != name:
                    notes.append(f"{where}: the column {column.label} is not mapped")
            table = {
                "file": data["file"],
                "sheet": data["sheet"],
                "layout": layout,
                "header": 1 if layout == "columns" else data["header_row"],
                "delimiter": data["delimiter"],
                "type": mapping.type,
                "name": _clean(name),
                "columns": columns,
            }
            tables.append({k: v for k, v in table.items() if v is not None})
    return tables, notes
