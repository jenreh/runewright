import pytest
from runewright.evidence import Evidence
from runewright.proposing.candidates import (
    batches,
    group_kinds,
    keep_quoted,
    table_candidates,
)
from runewright.proposing.domain import (
    Column,
    Layout,
    Link,
    PassageAnswer,
    Role,
    TableMapping,
    Thing,
)


def _record(record_id: str, document: str, text: str = "x") -> Evidence:
    return Evidence(id=record_id, document_id=document, kind="prose", text=text)


def test_an_item_without_an_exact_quote_is_dropped() -> None:
    record = _record("e1", "d1", "Pump P-1 stands in the pump-\nroom.")
    answer = PassageAnswer(
        things=[
            Thing(name="P-1", kind="pump", quote="Pump P-1"),
            Thing(name="P-2", kind="pump", quote="Pump P-2"),
            Thing(name="pumproom", kind="room", quote="pumproom"),
        ],
        relations=[
            Link(source="P-1", relation="IN", target="pumproom", quote="made up")
        ],
    )

    found = keep_quoted(answer, record)

    assert [t.name for t in found.things] == ["P-1", "pumproom"]
    assert found.relations == []


def test_batches_take_from_all_documents() -> None:
    records = [_record(f"a{i}", "a") for i in range(4)] + [_record("b0", "b")]

    first, second, third = batches(records, size=2)

    assert [r.id for r in first] == ["a0", "b0"]
    assert [r.id for r in [*second, *third]] == ["a1", "a2", "a3"]


def test_kinds_are_counted_by_documents() -> None:
    kinds = group_kinds(
        [("Pump", "P-1", "a"), ("pump", "P-1", "a"), ("pump", "P-2", "b")]
    )

    assert kinds["pump"].documents == {"a", "b"}
    assert kinds["pump"].mentions == 3
    assert kinds["pump"].examples[0] == "P-1"


def _mapping(layout: Layout, *columns: Column, kind: str = "pump") -> TableMapping:
    return TableMapping(
        record="t1", document="d1", layout=layout, kind=kind, columns=list(columns)
    )


def _column(label: str, role: Role, target_kind: str = "") -> Column:
    return Column(
        label=label,
        name=label.lower().replace(" ", "_"),
        role=role,
        unit="bar" if role == "measured_value" else "",
        target_kind=target_kind,
    )


def _table(header: list[str], rows: list[list[str]]) -> Evidence:
    data = {"header": header, "rows": rows}
    return Evidence(id="t1", document_id="d1", kind="table", text="", data=data)


def test_a_row_becomes_a_thing_with_attributes_and_relations() -> None:
    record = _table(["Tag", "Pressure", "Standard"], [["P-1", "16", "ISO 9906"]])
    mapping = _mapping(
        "rows_are_things",
        _column("Tag", "identifier"),
        _column("Pressure", "measured_value"),
        _column("Standard", "reference", "norm"),
    )

    found = table_candidates(record, mapping)

    assert found.things == [("pump", "P-1", "d1"), ("norm", "ISO 9906", "d1")]
    assert [(a.kind, a.name, a.type, a.unit) for a in found.attributes] == [
        ("pump", "tag", "text", ""),
        ("pump", "pressure", "number", "bar"),
    ]
    assert found.links == [("pump", "STANDARD", "norm", "d1")]


def test_a_row_number_is_not_a_name() -> None:
    record = _table(["Terminal"], [["1"], ["2"]])
    mapping = _mapping("rows_are_things", _column("Terminal", "name"), kind="terminal")

    found = table_candidates(record, mapping)

    assert [name for _, name, _ in found.things] == ["Terminal 1", "Terminal 2"]


def test_columns_that_are_things_give_one_thing_each() -> None:
    record = _table(["Property", "SRK50", "SRK60"], [["Pressure", "5", "6"]])
    mapping = _mapping("columns_are_things", _column("Pressure", "measured_value"))

    found = table_candidates(record, mapping)

    assert [name for _, name, _ in found.things] == ["SRK50", "SRK60"]
    assert [a.name for a in found.attributes] == ["pressure"]


def test_a_data_sheet_gives_attributes_of_one_kind() -> None:
    record = _table(["Property", "Value"], [["Pressure", "5"]])
    mapping = _mapping("name_value_sheet", _column("Pressure", "measured_value"))

    found = table_candidates(record, mapping)

    assert found.things == []
    assert [(a.kind, a.name) for a in found.attributes] == [("pump", "pressure")]


@pytest.mark.parametrize(
    ("layout", "header", "rows", "label", "words"),
    [
        ("rows_are_things", ["Tag", "State"], [["P-1", "New"], ["P-2", ""]], "State", True),
        ("rows_are_things", ["Tag", "State"], [["P-1", "New"], ["P-2", "7 A"]], "State", False),
        ("name_value_sheet", ["Property", "Value"], [["State", "New"]], "State", True),
        ("name_value_sheet", ["State", "New"], [], "State", True),
        ("columns_are_things", ["Ann", "Bob"], [["a@x.de", "b@x.de"]], "a@x.de | b@x.de", True),
        # Nothing is known about a column without values
        ("name_value_sheet", ["Pay + bonus in %", "+ bonus in %"], [], "Pay + bonus in %", False),
        ("name_value_sheet", ["Pay"], [["+ bonus in %"]], "+ bonus in %", False),
        ("rows_are_things", ["Tag", "State"], [["P-1", ""]], "State", False),
        ("rows_are_things", ["Tag", "Sta- te"], [["P-1", "New"]], "State", False),
    ],
)  # fmt: skip
def test_a_column_of_words_is_noticed(layout, header, rows, label, words) -> None:
    mapping = _mapping(layout, _column(label, "measured_value"))

    (found,) = table_candidates(_table(header, rows), mapping).attributes

    assert (found.type, found.only_words) == ("number", words)
