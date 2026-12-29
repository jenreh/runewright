import json
from datetime import date

import pytest
from runewright.correcting import CorrectionError, new_entry, parse_fact
from runewright.correcting.domain import Action
from runewright.ontology import Ontology

DAY = date(2026, 12, 27)
STANDS = "Machine:P-1 -LOCATED_IN-> Room:hall 7"


def _new(data, action: Action, *facts: str, log=(), **more):
    ontology = Ontology.model_validate(data)
    parsed = [parse_fact(f, ontology) for f in facts]
    return new_entry(list(log), ontology, action, parsed, day=DAY, by="user-1", **more)


def test_a_relation_is_stored_with_the_ids_of_the_ontology(data) -> None:
    entry = _new(data, "add", STANDS, reason="said in a meeting")

    assert entry.id == "c0001"
    line = json.loads(entry.line())
    assert line["new"] == {
        "relation": "r1",
        "from": {"type": "t1", "name": "P-1"},
        "to": {"type": "t2", "name": "hall 7"},
    }
    assert line["kind"] == "relation"
    assert line["date"] == "2026-12-27"
    assert line["by"] == "user-1"


def test_a_thing_can_have_an_owner_and_values(data) -> None:
    entry = _new(data, "add", "Machine:Q1 @ UE410 - left", values={"pressure": "7,5"})

    line = json.loads(entry.line())
    assert line["new"] == {
        "type": "t1",
        "name": "Q1",
        "within": "UE410 - left",
        "attributes": {"pressure": "7,5"},
    }


@pytest.mark.parametrize(
    ("fact", "message"),
    [
        ("Pump:P-1", "no type Pump"),
        ("P-1", "Type:name"),
        ("Machine:P-1 -HOLDS-> Room:a", "no relation HOLDS"),
        ("Room:a -LOCATED_IN-> Machine:P-1", "does not allow"),
    ],
)
def test_a_fact_that_the_ontology_does_not_allow_is_refused(
    data, fact: str, message: str
) -> None:
    with pytest.raises(CorrectionError, match=message):
        _new(data, "add", fact)


def test_an_unknown_value_is_refused(data) -> None:
    with pytest.raises(CorrectionError, match="no attribute colour"):
        _new(data, "add", "Machine:P-1", values={"colour": "red"})


def test_a_second_correction_of_a_fact_shows_the_first(data) -> None:
    first = _new(data, "remove", STANDS)

    with pytest.raises(CorrectionError, match="c0001"):
        _new(data, "confirm", STANDS, log=[first])

    again = _new(data, "confirm", STANDS, log=[first], again=True)
    assert again.id == "c0002"


def test_two_things_that_are_kept_apart_are_not_joined(data) -> None:
    apart = _new(data, "keep_apart", "Room:a", "Room:b")

    with pytest.raises(CorrectionError, match="withdraw c0001"):
        _new(data, "merge", "Room:a", "Room:b", log=[apart], again=True)


def test_merge_keeps_the_first_thing(data) -> None:
    line = json.loads(_new(data, "merge", "Room:a", "Room:b").line())

    assert [t["name"] for t in line["old"]] == ["a", "b"]
    assert line["new"]["name"] == "a"


def test_merge_needs_two_different_things(data) -> None:
    with pytest.raises(CorrectionError, match="two different"):
        _new(data, "merge", "Room:a", "Room:a")


def test_only_an_active_entry_can_be_withdrawn(data) -> None:
    first = _new(data, "remove", STANDS)
    back = _new(data, "withdraw", log=[first], withdraws="c0001")

    assert back.id == "c0002"
    with pytest.raises(CorrectionError, match="c0001"):
        _new(data, "withdraw", log=[first, back], withdraws="c0001")
    # the fact is free again
    assert _new(data, "confirm", STANDS, log=[first, back]).id == "c0003"
