from pathlib import Path

import pytest
from runewright.correcting import load_log
from runewright.evidence import Evidence, save_evidence
from runewright_cli.main import app
from typer.testing import CliRunner

STANDS = "Machine:P-1 -LOCATED_IN-> Room:hall 7"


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
