import json
from pathlib import Path

import openpyxl
import pytest
import yaml
from runewright.cli import app
from runewright.evidence import load_evidence
from runewright.exporting.domain import with_version
from runewright.ontology import Ontology
from runewright.proposing import TableMapping, runic_tables
from runewright.reading import read_documents
from runic.rag import load_ontology as runic_ontology
from runic.rag.corrections import load_corrections
from runic.rag.tables import load_tables, read_table
from typer.testing import CliRunner


def _run(*args: str):
    return CliRunner().invoke(app, list(args))


def _column(label: str, name: str, role: str, target: str = "") -> dict:
    return {
        "label": label,
        "name": name,
        "role": role,
        "unit": "",
        "target_kind": target,
    }


def _mapping(record: str, *, confirmed: bool = True) -> TableMapping:
    return TableMapping.model_validate(
        {
            "record": record,
            "document": "list",
            "layout": "rows_are_things",
            "kind": "machine",
            "type": "Machine",
            "targets": {"Hall": "Room"},
            "columns": [
                _column("Tag", "tag", "identifier"),
                _column("Pressure [bar]", "pressure", "measured_value"),
                _column("Hall", "hall", "reference", "room"),
                _column("Remark", "remark", "note"),
            ],
            "confirmed": confirmed,
        }
    )


@pytest.fixture
def table(tmp_path: Path) -> Path:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Machines"
    sheet.append(["Machine list"])
    sheet.append(["Tag", "Pressure [bar]", "Hall", "Remark"])
    sheet.append(["P-1", 10, "hall 7", "new"])
    path = tmp_path / "list.xlsx"
    book.save(path)
    return path


def test_a_confirmed_table_is_read_by_runic(data, table, tmp_path) -> None:
    records = read_documents([table]).records
    ontology = Ontology.model_validate(data)

    mappings, notes = runic_tables(ontology, records, [_mapping(records[0].id)])

    target = tmp_path / "tables.yaml"
    target.write_text(yaml.safe_dump({"tables": mappings}), encoding="utf-8")
    spec = tmp_path / "ontology.yaml"
    spec.write_text(yaml.safe_dump(data), encoding="utf-8")
    loaded = load_tables(target, runic_ontology(spec))
    content = read_table(table, loaded, title="list", size=1200)
    [(_, extraction)] = content.found
    thing = extraction.entities[0]
    assert (thing.name, thing.type) == ("P-1", "Machine")
    assert thing.attributes == {"tag": "P-1", "pressure": "10"}
    assert [r.rel_type for r in extraction.relations] == ["LOCATED_IN"]
    assert notes == ["table of list: the column Remark is not mapped"]


def test_a_table_that_nobody_confirmed_is_left_out(data, table) -> None:
    records = read_documents([table]).records
    mapping = _mapping(records[0].id, confirmed=False)

    mappings, notes = runic_tables(Ontology.model_validate(data), records, [mapping])

    assert mappings == []
    assert "not confirmed" in notes[0]


@pytest.fixture
def project(data, table, write, tmp_path, monkeypatch: pytest.MonkeyPatch) -> Path:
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


@pytest.mark.parametrize(
    "text",
    [
        "id: a\nversion: 0.1.0\n",
        'id: a\n"version": "0.1.0"\n',
        "id: a\n'version' : '0.1.0'\n",
        "{id: a, version: 0.1.0}\n",
    ],
)
def test_a_release_sets_the_version_however_it_is_written(text: str) -> None:
    assert yaml.safe_load(with_version(text, "1.0.0")) == {
        "id": "a",
        "version": "1.0.0",
    }


def test_only_the_value_of_the_version_changes() -> None:
    text = "# head\nversion: 0.1.0  # why\nmeta:\n  version: 7\n"

    assert with_version(text, "1.0.0") == text.replace("0.1.0", '"1.0.0"')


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
