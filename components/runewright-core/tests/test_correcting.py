import json
from datetime import date
from pathlib import Path

import pytest
from runewright.cli import app
from runewright.correcting import CorrectionError, load_log, new_entry, parse_fact
from runewright.evidence import Evidence, save_evidence
from runewright.ontology import Ontology
from typer.testing import CliRunner

DAY = date(2026, 12, 27)
STANDS = "Machine:P-1 -LOCATED_IN-> Room:hall 7"


def _new(data, action: str, *facts: str, log=(), **more):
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


@pytest.fixture
def folder(data, write, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    write(data, "ontology.yaml")
    text = "Before the reset. Pump P-1 stands in hall 7 next to the door."
    record = Evidence(id="e1", document_id="manual", page=4, kind="prose", text=text)
    save_evidence([record], tmp_path / "evidence.jsonl")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _run(*args: str):
    return CliRunner().invoke(app, ["correct", *args])


def test_the_command_finds_the_words_around_a_quote(folder: Path) -> None:
    result = _run("add", STANDS, "--by", "u1", "--quote", "P-1 stands in hall 7")

    assert result.exit_code == 0, result.output
    [entry] = load_log(folder / "corrections.jsonl")
    assert entry.source is not None
    assert entry.source.model_dump() == {
        "document": "manual",
        "quote": "P-1 stands in hall 7",
        "page": 4,
        "record": "e1",
        "before": "Before the reset. Pump ",
        "after": " next to the door.",
    }


def test_a_quote_that_no_record_has_is_refused(folder: Path) -> None:
    result = _run("add", STANDS, "--by", "u1", "--quote", "in hall 9")

    assert result.exit_code == 1
    assert "no record" in result.output
    assert not (folder / "corrections.jsonl").exists()


def test_every_action_has_a_command_and_the_list_shows_them(folder: Path) -> None:
    by = ("--by", "u1")
    assert _run("add", "Room:a", *by).exit_code == 0
    assert _run("change", "Room:b", "Room:c", *by).exit_code == 0
    assert _run("remove", "Room:d", *by).exit_code == 0
    assert _run("confirm", "Room:e", *by).exit_code == 0
    assert _run("merge", "Room:f", "Room:g", *by).exit_code == 0
    assert _run("keep-apart", "Room:h", "Room:i", *by).exit_code == 0
    assert _run("withdraw", "c0001", *by).exit_code == 0

    listed = _run("list").output

    assert "c0001 add Room a (withdrawn)" in listed
    assert "c0002 change Room b to Room c" in listed
    assert "c0005 merge Room f, Room g" in listed
    assert "c0007 withdraw c0001" in listed
    assert "without a source" in _run("add", "Room:z", *by).output


def test_a_damaged_log_is_reported(folder: Path) -> None:
    (folder / "corrections.jsonl").write_text("{}\n", encoding="utf-8")

    result = _run("list")

    assert result.exit_code == 1
    assert "line 1" in result.output
