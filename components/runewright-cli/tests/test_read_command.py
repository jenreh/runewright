from pathlib import Path

import docx
import pytest
from runewright.evidence import load_evidence
from runewright.project import create_project
from runewright_cli.main import app
from typer.testing import CliRunner

from tests.support.drawings import TITLE_BLOCK, floor_plan, mechanical

runner = CliRunner()


@pytest.fixture(params=["pypdfium2", "pymupdf"])
def library(request: pytest.FixtureRequest) -> str:
    return request.param


def _run(*args):
    return runner.invoke(app, [str(a) for a in args])


def test_new_and_read(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    created = _run("new", "pumps", "--profile", "local", "--language", "de")
    assert created.exit_code == 0, created.output
    (tmp_path / "pumps" / "documents" / "a.txt").write_text("Pump P-1 runs.")
    monkeypatch.chdir(tmp_path / "pumps")

    result = _run("read", "documents")

    assert result.exit_code == 0, result.output
    assert "a: 1 passages, 0 tables" in result.output
    (record,) = load_evidence(tmp_path / "pumps" / "evidence.jsonl").values()
    assert record.text == "Pump P-1 runs."


def test_read_fails_if_a_file_is_damaged(tmp_path) -> None:
    (tmp_path / "a.pdf").write_bytes(b"x")

    result = _run("read", tmp_path, "--out", tmp_path / "e.jsonl")

    assert result.exit_code == 1
    assert "a.pdf" in result.stderr


def test_read_reports_a_missing_path(tmp_path) -> None:
    result = _run("read", tmp_path / "none")

    assert result.exit_code == 1
    assert "does not exist" in result.stderr


def test_new_reports_an_error(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    result = _run("new", "pumps")

    assert result.exit_code == 1
    assert "--customer-agreed" in result.stderr


def test_the_profile_of_a_project_cannot_be_changed_by_an_option(
    test_files, tmp_path, monkeypatch
) -> None:
    create_project(tmp_path, "p", "local", ["en"])
    monkeypatch.chdir(tmp_path / "p")

    result = _run("test", *test_files, "--profile", "cloud")

    assert result.exit_code == 1
    assert "local" in result.stderr
    # Without the option the project decides, so a local address is needed.
    assert "--base-url" in _run("test", *test_files).stderr


def test_read_shows_conflicts_to_a_person(
    tmp_path: Path, library: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    mechanical(tmp_path / "M-1001_rev_C.pdf", fields=TITLE_BLOCK)

    result = runner.invoke(app, ["read", "M-1001_rev_C.pdf", "--pdf-library", library])

    assert result.exit_code == 0, result.output
    assert "conflict: M-1001_rev_C, revision: title block B, file name C" in (
        result.output
    )
    assert "not confirmed by a second source: scale, title" in result.output


def test_a_wrong_room_pattern_is_reported(tmp_path: Path) -> None:
    path = floor_plan(tmp_path / "plan.pdf")

    result = runner.invoke(app, ["read", str(path), "--room-pattern", "("])

    assert result.exit_code == 1
    assert "room pattern" in result.output


def test_read_command_takes_the_parser(tmp_path) -> None:
    pytest.importorskip("docling")
    source = docx.Document()
    source.add_paragraph("Pump P-1 runs.")
    source.save(str(tmp_path / "pump.docx"))
    out = tmp_path / "evidence.jsonl"

    cache = tmp_path / "cache"
    args = ["read", str(tmp_path), "--parser", "docling", "--out", str(out)]

    result = runner.invoke(app, [*args, "--cache", str(cache)])

    assert list(cache.glob("*.json"))
    assert result.exit_code == 0, result.output
    assert "Pump P-1 runs." in out.read_text(encoding="utf-8")
