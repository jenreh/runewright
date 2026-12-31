from pathlib import Path

import pytest
import yaml
from runewright.exporting.domain import with_version
from runewright.ontology import Ontology
from runewright.proposing import runic_tables
from runewright.reading import read_documents
from runic.rag import load_ontology as runic_ontology
from runic.rag.extraction.tables import load_tables, read_table

from tests.support.tables import _mapping, machine_list


@pytest.fixture
def table(tmp_path: Path) -> Path:
    return machine_list(tmp_path)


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
