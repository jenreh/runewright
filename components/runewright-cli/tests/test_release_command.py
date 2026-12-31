import json
from pathlib import Path

import pytest
import yaml
from runewright.evidence import load_evidence
from runewright.ontology import Ontology
from runewright_cli.main import app
from runic.rag import load_ontology as runic_ontology
from runic.rag.corrections.schema import load_corrections
from runic.rag.extraction.tables import load_tables
from typer.testing import CliRunner

from tests.support.tables import _mapping, machine_list


def _run(*args: str):
    return CliRunner().invoke(app, list(args))


@pytest.fixture
def project(data, write, tmp_path, monkeypatch: pytest.MonkeyPatch) -> Path:
    machine_list(tmp_path)
    write(data, "ontology.yaml")
    monkeypatch.chdir(tmp_path)
    assert _run("read", "list.xlsx").exit_code == 0
    [record] = load_evidence(tmp_path / "evidence.jsonl")
    content = {record: _mapping(record).model_dump(mode="json")}
    (tmp_path / "tables.yaml").write_text(yaml.safe_dump(content), encoding="utf-8")
    added = _run("correct", "add", "Room:hall 8", "--by", "u1")
    assert added.exit_code == 0, added.output
    return tmp_path


def _report(folder: Path, *, digest: str | None = None) -> str:
    ontology = Ontology.model_validate(
        yaml.safe_load((folder / "ontology.yaml").read_text("utf-8"))
    )
    report = {
        "ontology": ontology.id,
        "version": ontology.version,
        "digest": digest or ontology.digest(),
        "model": "m",
        "half": "confirm",
        "runs": 1,
        "passages": 1,
        "failed": 0,
        "measures": [],
        "suggestions": [],
        "lost_values": [],
    }
    (folder / "report.json").write_text(json.dumps(report), encoding="utf-8")
    return "report.json"


def test_a_release_holds_what_runic_reads(project: Path) -> None:
    result = _run("release", "1.0.0", "--report", _report(project))

    assert result.exit_code == 0, result.output
    folder = project / "releases" / "1.0.0"
    spec = runic_ontology(folder / "ontology.yaml")
    assert spec.version == "1.0.0"
    assert load_tables(folder / "tables.yaml", spec)
    assert [c.id for c in load_corrections(folder / "corrections.jsonl")] == ["c0001"]
    manifest = yaml.safe_load((folder / "release.yaml").read_text("utf-8"))
    assert manifest["last_correction"] == "c0001"
    assert manifest["reason"] == ""
    assert "1 correction without a source" in result.output
    assert "1 type and 0 relations are still proposed" in result.output


def test_a_release_needs_a_test_or_a_reason(project: Path) -> None:
    without = _run("release", "1.0.0")
    stale = _run("release", "1.0.0", "--report", _report(project, digest="old"))

    assert without.exit_code == 1
    assert "no test report" in without.output
    assert "another state of the ontology" in stale.output
    assert not (project / "releases").exists()

    anyway = _run("release", "1.0.0", "--anyway", "first workshop")
    assert anyway.exit_code == 0, anyway.output
    manifest = project / "releases" / "1.0.0" / "release.yaml"
    assert yaml.safe_load(manifest.read_text("utf-8"))["reason"] == "first workshop"


def test_a_version_is_released_once_and_is_no_path(project: Path) -> None:
    assert _run("release", "1.0.0", "--anyway", "x").exit_code == 0

    again = _run("release", "1.0.0", "--anyway", "x")
    path = _run("release", "../1", "--anyway", "x")

    assert "exists already" in again.output
    assert "not a version" in path.output
    assert (again.exit_code, path.exit_code) == (1, 1)


def test_errors_in_the_structure_stop_a_release(data, write, project: Path) -> None:
    data["questions"][0]["paths"] = []
    write(data, "ontology.yaml")

    result = _run("release", "1.0.0", "--anyway", "x")

    assert result.exit_code == 1
    assert not (project / "releases").exists()


def test_the_newest_release_is_exported(project: Path) -> None:
    _run("release", "2.0.0", "--anyway", "x")
    _run("release", "1.5.0", "--anyway", "x")

    result = _run("export", "runic", "--out", "out")

    assert result.exit_code == 0, result.output
    assert runic_ontology(project / "out" / "ontology.yaml").version == "1.5.0"
    assert sorted(p.name for p in (project / "out").iterdir()) == [
        "corrections.jsonl",
        "ontology.yaml",
        "tables.yaml",
    ]
    older = _run("export", "runic", "--out", "out2", "--release", "2.0.0")
    assert older.exit_code == 0


def test_an_export_does_not_replace_files_unasked(project: Path) -> None:
    _run("release", "1.0.0", "--anyway", "x")

    here = _run("export", "runic", "--out", ".", "--force")
    first = _run("export", "runic", "--out", "out")
    second = _run("export", "runic", "--out", "out")
    forced = _run("export", "runic", "--out", "out", "--force")

    assert "folder of the project" in here.output
    assert (first.exit_code, second.exit_code, forced.exit_code) == (0, 1, 0)
    assert "--force" in second.output


def test_there_is_nothing_to_export_without_a_release(project: Path) -> None:
    result = _run("export", "runic", "--out", "out")

    assert result.exit_code == 1
    assert "no release" in result.output
