import pytest
from runewright.reading import Heading, Paragraph, Table, join_continued, profile


def test_tables_with_the_same_header_are_joined() -> None:
    header = ["Tag", "Room"]

    blocks = join_continued(
        [
            Table(rows=[header, ["P-1", "R-1"]], page=1),
            Table(rows=[header, ["P-2", "R-2"]], page=2),
            Paragraph(text="x"),
            Table(rows=[header, ["P-3", "R-3"]]),
        ]
    )

    assert [type(b).__name__ for b in blocks] == ["Table", "Paragraph", "Table"]
    assert isinstance(blocks[0], Table)
    assert blocks[0].rows == [header, ["P-1", "R-1"], ["P-2", "R-2"]]


def test_tables_of_different_sections_stay_apart() -> None:
    table = Table(rows=[["Tag"], ["P-1"]])

    blocks = join_continued([table, Heading(level=1, text="B"), table])

    assert len(blocks) == 3


def test_a_title_row_above_the_header_becomes_the_caption() -> None:
    table = profile([["Pump list", "", ""], ["Tag", "Room", "Note"], ["P-1", "R", ""]])

    assert table.caption == "Pump list"
    assert table.header == ["Tag", "Room", "Note"]
    assert table.rows == [["P-1", "R", ""]]


def test_a_table_of_numbers_has_no_header() -> None:
    table = profile([["1", "2"], ["3", "4"]])

    assert table.header == ["column 1", "column 2"]
    assert len(table.rows) == 2


def test_the_profile_of_a_column() -> None:
    rows = [["Pressure", "Kind", "Since"]]
    rows += [[f"{i} bar", "pump", "2024-01-0" + str(i)] for i in range(1, 7)]
    rows += [["", "pump", ""]]

    pressure, kind, since = profile(rows).columns

    assert pressure.type == "number"
    assert pressure.units == ["bar"]
    assert pressure.samples == ["1 bar", "2 bar", "3 bar", "4 bar", "5 bar"]
    assert pressure.empty == pytest.approx(1 / 7)
    assert pressure.distinct == 1.0
    assert (kind.type, kind.distinct) == ("text", 1 / 7)
    assert since.type == "date"


def test_german_numbers_are_numbers() -> None:
    (column,) = profile([["Gewicht (kg)"], ["1.200,5"], ["3"]]).columns

    assert (column.type, column.units) == ("number", ["kg"])
