import json

from runewright_cli.main import app
from typer.testing import CliRunner

runner = CliRunner()


def _run(*args):
    return runner.invoke(app, ["ontology", *map(str, args)])


def test_check_passes(data, write) -> None:
    result = _run("check", write(data))

    assert result.exit_code == 0
    assert "2 types, 1 relations, no problems" in result.output


def test_check_lists_findings_and_fails_on_errors(data, write) -> None:
    data["questions"].append({"id": "q2", "text": "?", "priority": "must"})

    result = _run("check", write(data))

    assert result.exit_code == 1
    assert "error: q2" in result.output


def test_check_reports_a_file_that_cannot_be_loaded(data, write) -> None:
    data["types"][0]["name"] = "machine"

    result = _run("check", write(data))

    assert result.exit_code == 1
    assert "no valid type name" in result.stderr


def test_check_goes_through_all_files(data, write, tmp_path) -> None:
    result = _run("check", tmp_path / "none.yaml", write(data))

    assert result.exit_code == 1
    assert "no problems" in result.output


def test_card_and_schema(data, write) -> None:
    path = write(data)

    assert "- Machine:" in _run("card", path).output
    assert "FoundThing" in json.loads(_run("schema", path).output)["$defs"]


def test_card_fails_on_a_wrong_file(tmp_path) -> None:
    result = _run("card", tmp_path / "none.yaml")

    assert result.exit_code == 1
    assert "cannot be read" in result.stderr


def test_diff(data, write) -> None:
    old = write(data, "old.yaml")
    data["types"][1]["definition"] = "A hall."

    result = _run("diff", old, write(data, "new.yaml"))

    assert result.exit_code == 0
    assert "changed type Room (definition), needs a new reading" in result.output
    assert "no changes" in _run("diff", old, old).output
