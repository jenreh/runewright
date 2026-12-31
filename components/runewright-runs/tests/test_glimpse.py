"""The sentence that the page shows while a run reads."""

import pytest
from runewright.evidence import Evidence
from runewright.ontology import Ontology
from runewright.testing import Reading, ReadRelation, ReadThing, RefusedRelation
from runewright_runs.backend import glimpse
from runewright_runs.backend.models import Source, Word

from tests.support.runs import ONTOLOGY

SOURCE = Source(id=7, name="manual.pdf", subject="Pump station", language="en")


def _words(text: str, **names: str) -> str:
    """Return the sentence with ``[name|type]`` for each thing."""
    named = {name.replace("_", " "): type_ for name, type_ in names.items()}
    return "".join(
        f"[{word.text}|{word.type}]" if word.type else word.text
        for word in glimpse.words(text, named)
    )


def test_the_names_of_things_are_marked() -> None:
    assert _words("The pump stands in room 2.", pump="Pump", room_2="Room") == (
        "The [pump|Pump] stands in [room 2|Room]."
    )


def test_the_sentence_with_most_things_is_shown() -> None:
    text = "The pump is old. The pump stands in room 2. Room 2 is cold."

    assert _words(text, pump="Pump", room_2="Room") == (
        "The [pump|Pump] stands in [room 2|Room]."
    )


def test_a_longer_name_is_not_cut_at_a_shorter_one() -> None:
    assert _words("The oil pump runs.", pump="Pump", oil_pump="Oil pump") == (
        "The [oil pump|Oil pump] runs."
    )
    assert _words("The pump house is old.", pump="Pump", pump_house="House") == (
        "The [pump house|House] is old."
    )


@pytest.mark.parametrize("text", ["The pumps run.", "A (heatpump) runs."])
def test_a_name_inside_a_word_is_not_marked(text) -> None:
    assert _words(text, pump="Pump") == text


def test_a_name_with_special_characters_is_only_text() -> None:
    assert glimpse.words("Valve (V.1)* leaks.", {"(V.1)*": "Valve"}) == [
        Word(text="Valve "),
        Word(text="(V.1)*", type="Valve"),
        Word(text=" leaks."),
    ]


@pytest.mark.parametrize(
    ("name", "written"), [("10 μm", "10 µm"), ("İzmir", "izmir"), ("Pump", "PUMP")]
)
def test_a_name_in_another_spelling_still_has_its_type(name, written) -> None:
    """The first two look the same to a person and differ for the program."""
    shown = glimpse.words(f"See {written} here.", {name: "Thing", "see": "Other"})

    assert [(word.text, word.type) for word in shown if word.type] == [
        ("See", "Other"),
        (written, "Thing"),
    ]


def test_a_long_sentence_is_cut_around_the_first_thing() -> None:
    before, after = "word " * 100, " word" * 100

    shown = _words(f"{before}pump{after}.", pump="Pump")

    assert shown.startswith("… word")
    assert "[pump|Pump]" in shown
    assert shown.endswith("word …")
    assert len(shown) < 260


def test_a_sentence_without_things_is_shown_as_it_is() -> None:
    assert _words("Nothing here.\nNor here.") == "Nothing here."
    assert glimpse.words("  ", {"pump": "Pump"}) == []


# ── What is said about the relation ────────────────────────────────────────

RECORD = Evidence(
    id="1", document_id="manual.pdf", page=3, kind="prose", text="P-1 is in R-1."
)
THINGS = [
    ReadThing(name="P-1", type="Pump"),
    ReadThing(name="R-1", type="Room"),
    ReadThing(name="is", type="Other"),
]


def _read(**values: object) -> glimpse.Glimpse:
    reading = Reading.model_validate(
        {"record": "1", "document": "manual.pdf", "things": THINGS, **values}
    )
    ontology = Ontology.model_validate(ONTOLOGY)
    return glimpse.of_reading(SOURCE, RECORD, reading, ontology)


def test_an_allowed_relation_is_said_in_words() -> None:
    relation = ReadRelation(source="P-1", rel_type="LOCATED_IN", target="R-1")

    seen = _read(relations=[relation])

    assert (seen.relation, seen.refused) == ("Pump stands in Room", "")
    assert (seen.document, seen.page, seen.language) == ("Pump station", 3, "en")


def test_a_refused_relation_says_why() -> None:
    refused = RefusedRelation(
        source="R-1",
        rel_type="LOCATED_IN",
        target="P-1",
        reason="not_allowed",
    )

    seen = _read(refused=[refused])

    assert (seen.relation, seen.refused) == ("Room stands in Pump", "not_allowed")


def test_a_thing_without_a_fitting_type_is_not_marked() -> None:
    assert [word.type for word in _read().words if word.type] == ["Pump", "Room"]
