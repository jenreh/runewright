"""A machine list in a spreadsheet, and how its columns are mapped."""

from pathlib import Path

import openpyxl
from runewright.proposing import TableMapping


def _column(label: str, name: str, role: str, target: str = "") -> dict:
    return {
        "label": label,
        "name": name,
        "role": role,
        "unit": "",
        "target_kind": target,
    }


def _mapping(record: str, *, confirmed: bool = True) -> TableMapping:
    return TableMapping.model_validate(
        {
            "record": record,
            "document": "list",
            "layout": "rows_are_things",
            "kind": "machine",
            "type": "Machine",
            "targets": {"Hall": "Room"},
            "columns": [
                _column("Tag", "tag", "identifier"),
                _column("Pressure [bar]", "pressure", "measured_value"),
                _column("Hall", "hall", "reference", "room"),
                _column("Remark", "remark", "note"),
            ],
            "confirmed": confirmed,
        }
    )


def machine_list(folder: Path) -> Path:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Machines"
    sheet.append(["Machine list"])
    sheet.append(["Tag", "Pressure [bar]", "Hall", "Remark"])
    sheet.append(["P-1", 10, "hall 7", "new"])
    path = folder / "list.xlsx"
    book.save(path)
    return path
