from runewright.evidence import Evidence
from runewright.ontology import load_ontology
from runewright.testing import Extraction, Subject, check_extraction

TEXT = "Pump P-1 stands in room R-2. The unit has 16 bar."


def _check(data, write, things, relations=(), *, text=TEXT, subject=None):
    ontology = load_ontology(write(data))
    record = Evidence(id="e1", document_id="d1", kind="prose", text=text)
    return check_extraction(
        ontology,
        record,
        subject or Subject(name="d1"),
        Extraction(entities=list(things), relations=list(relations)),
    )


def _thing(name, type_="Machine", quote="Pump P-1", **values):
    return {"name": name, "type": type_, "quote": quote, "attributes": values}


def _rel(source, target, rel="LOCATED_IN", quote="stands in room"):
    return {"source": source, "rel_type": rel, "target": target, "quote": quote}


BOTH = (_thing("P-1"), _thing("R-2", "Room", "room R-2"))


def test_a_thing_with_an_exact_quote_is_kept(data, write) -> None:
    reading = _check(data, write, [_thing("P-1", quote="PUMP p-1,")])

    assert [(t.name, t.type) for t in reading.things] == [("P-1", "Machine")]
    assert (reading.quotes, reading.exact_quotes) == (1, 1)


def test_an_invented_quote_drops_the_thing(data, write) -> None:
    reading = _check(data, write, [_thing("P-9", quote="Pump P-9")])

    assert reading.things == []
    assert (reading.quotes, reading.exact_quotes) == (1, 0)


def test_an_almost_exact_quote_keeps_what_was_found(data, write) -> None:
    """As in runic, but the measure still counts what the model copied exactly."""
    things = [_thing("P-1", quote="Pump... stands"), BOTH[1]]

    reading = _check(data, write, things, [_rel("P-1", "R-2", quote="stannds in room")])

    assert [t.name for t in reading.things] == ["P-1", "R-2"]
    assert (len(reading.relations), reading.refused) == (1, [])
    assert (reading.quotes, reading.exact_quotes) == (3, 1)


def test_a_repaired_word_does_not_prove_a_name_or_a_value(data, write) -> None:
    """As in runic: "chlorite" is not proven by the word "chloride"."""
    text = "Pump P-1 carries chloride to room R-2."
    slip = "carries chlorite to"
    things = [
        _thing("P-1", quote="Pump P-1"),
        _thing("R-2", "Room", "room R-2"),
        _thing("chlorite", quote=slip),
        _thing("P-7", quote=slip, medium="chlorite"),
        _thing("chloride", quote=slip),
    ]
    relations = [_rel("P-1", "chlorite", quote=slip), _rel("P-1", "R-2", quote=slip)]

    reading = _check(data, write, things, relations, text=text)

    assert [t.name for t in reading.things] == ["P-1", "R-2", "chloride"]
    assert [r.target for r in reading.relations] == ["R-2"]
    assert [r.reason for r in reading.refused] == ["quote not in the text"]


def test_what_is_found_again_counts_once(data, write) -> None:
    others = [_thing("r 2", "Other", "room R-2"), _thing("16 bar", "Other", "16 bar")]
    again = [_thing("p 1"), _rel("P 1", "r-2"), _rel("P-1", "nobody")]

    reading = _check(
        data,
        write,
        [others[0], *BOTH, again[0], *others],
        [_rel("P-1", "R-2"), again[1], again[2], again[2]],
    )

    # A name with a type is not also of the type Other
    assert [(t.name, t.type) for t in reading.things] == [
        ("P-1", "Machine"),
        ("R-2", "Room"),
        ("16 bar", "Other"),
    ]
    assert len(reading.relations) == 1
    assert len(reading.refused) == 1


def test_a_name_with_two_types_keeps_both(data, write) -> None:
    """The measures must show it, because the graph would have two nodes."""
    reading = _check(data, write, [_thing("P-1"), _thing("P-1", "Room")])

    assert [t.type for t in reading.things] == ["Machine", "Room"]


def test_a_reversed_relation_is_turned(data, write) -> None:
    reading = _check(data, write, BOTH, [_rel("R-2", "P-1")])

    (found,) = reading.relations
    assert (found.source, found.target, found.turned) == ("P-1", "R-2", True)


def test_relations_that_the_ontology_does_not_allow_are_refused(data, write) -> None:
    relations = [
        _rel("P-1", "R-2", rel="OWNS"),
        _rel("P-1", "nobody"),
        _rel("P-1", "R-2", quote="not there"),
    ]

    reading = _check(data, write, BOTH, relations)

    assert reading.relations == []
    assert [r.reason for r in reading.refused] == [
        "not allowed",
        "end not found",
        "quote not in the text",
    ]


def test_the_other_names_of_the_subject_become_its_name(data, write) -> None:
    data["main"] = "Machine"
    subject = Subject(name="P-1", aliases=["the unit"])

    reading = _check(
        data,
        write,
        [_thing("the unit", quote="The unit"), BOTH[1]],
        [_rel("the unit", "R-2")],
        subject=subject,
    )

    assert reading.things[0].name == "P-1"
    assert reading.relations[0].source == "P-1"


def test_names_with_a_fixed_form_are_found_without_the_model(data, write) -> None:
    data["types"][0]["pattern"] = r"P-\d"

    reading = _check(data, write, [])

    assert [(t.name, t.type) for t in reading.things] == [("P-1", "Machine")]
    assert reading.quotes == 0


def test_values_without_an_attribute_are_reported(data, write) -> None:
    reading = _check(data, write, [_thing("P-1", pressure="16 bar", colour="red")])

    assert [(v.type, v.attribute) for v in reading.lost_values] == [
        ("Machine", "colour")
    ]


def test_a_type_that_the_ontology_does_not_have_is_dropped(data, write) -> None:
    reading = _check(data, write, [_thing("P-1", "Robot")])

    assert reading.things == []
