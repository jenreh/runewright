from runewright.ontology import load_ontology
from runewright.testing import (
    LostValue,
    Reading,
    ReadRelation,
    ReadThing,
    RefusedRelation,
    TestSet,
    measure,
    suggest,
)


def _reading(things, run=0, **more):
    found = [ReadThing(name=n, type=t) for n, t in things]
    return Reading(record="e1", document="d1", run=run, things=found, **more)


LINK = ReadRelation(source="P-1", rel_type="LOCATED_IN", target="R-2")
GOOD = [("P-1", "Machine"), ("R-2", "Room")]


def _measure(data, write, marks, readings):
    ontology = load_ontology(write(data))
    found = measure(ontology, readings, TestSet.model_validate(marks))
    return {m.code: m for m in found}


def test_a_good_reading_meets_all_limits(data, write, marks) -> None:
    reading = _reading(GOOD, relations=[LINK], quotes=3, exact_quotes=3)
    # Names must repeat before their types can be compared.
    again = reading.model_copy(update={"run": 1})

    found = _measure(data, write, marks, [reading, again])

    assert {m.met for m in found.values()} == {True}
    assert found["recall_relations"].value == 1.0


def test_confused_types_split_a_thing(data, write, marks) -> None:
    readings = [
        _reading([("P-1", "Machine")]),
        _reading([("p 1", "Room")], run=1),
        _reading([("P-1", "Machine")], run=2),
    ]

    found = _measure(data, write, marks, readings)

    assert found["same_type"].value == 2 / 3
    assert found["split_things"].value == 2.0
    assert found["same_type"].met is False


def test_shares_of_quotes_relations_and_other(data, write, marks) -> None:
    reading = _reading(
        [*GOOD, ("thing", "Other"), ("x", "Other")],
        relations=[LINK],
        refused=[
            RefusedRelation(
                source="a", rel_type="OWNS", target="b", reason="not allowed"
            )
        ],
        quotes=10,
        exact_quotes=9,
    )

    found = _measure(data, write, marks, [reading])

    assert found["exact_quotes"].value == 0.9
    assert found["allowed_relations"].value == 0.5
    assert found["other"].value == 0.5
    assert found["unrelated_things"].value == 0.0


def test_recall_and_precision_against_the_marks(data, write, marks) -> None:
    reading = _reading([("P-1", "Machine"), ("Z-9", "Machine")])

    found = _measure(data, write, marks, [reading])

    assert found["found_in_passage"].value == 0.5
    assert found["recall_things"].value == 0.5
    assert found["precision_things"].value == 0.5
    assert found["recall_relations"].value == 0.0
    assert found["precision_relations"].value is None
    assert found["precision_relations"].met is None


def test_suggestions_for_the_team(data, write, marks) -> None:
    reading = _reading(
        [
            ("P-1", "Machine"),
            ("P-1", "Room"),
            ("valve", "Other"),
            ("gear", "Other"),
            ("16 bar", "Machine"),
        ],
        lost_values=[LostValue(type="Room", attribute="area", item="R-2: area")],
    )
    second = _reading([("R-7", "Room")], run=1)
    ontology = load_ontology(write(data))

    codes = [
        s.code
        for s in suggest(ontology, [reading, second], TestSet.model_validate(marks))
    ]

    assert codes == [
        "merge_types",
        "add_type",
        "add_attribute",
        "value_as_thing",
        "no_relation",
        "read_twice",
    ]


def test_suggests_to_rename_a_relation_that_is_often_reversed(
    data, write, marks
) -> None:
    turned = LINK.model_copy(update={"turned": True})
    reading = _reading(GOOD, relations=[turned, turned, turned])
    ontology = load_ontology(write(data))

    found = suggest(ontology, [reading], TestSet.model_validate(marks))

    assert [s.code for s in found] == ["rename_relation"]
