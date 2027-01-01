from pathlib import Path

import pytest
from runewright.ontology import OntologyError, domain, dump_ontology, load_ontology
from runic.rag.ontology import file as runic_file

FINISHED = ["pump-station", "sick-manuals", "majorel-policies", "stulz-climate"]


@pytest.mark.parametrize("name", FINISHED)
def test_loads_the_example_files(name, examples) -> None:
    assert load_ontology(examples / f"{name}.ontology.yaml").types


@pytest.mark.parametrize("name", FINISHED)
def test_a_written_file_has_the_same_content(name, examples, tmp_path) -> None:
    ontology = load_ontology(examples / f"{name}.ontology.yaml")
    copy = tmp_path / "copy.yaml"

    copy.write_text(dump_ontology(ontology), encoding="utf-8")

    assert load_ontology(copy) == ontology


def test_accepts_the_runic_format_name(data, write) -> None:
    data["format"] = "runic-ontology/1"

    assert load_ontology(write(data)).format == "runic-ontology/1"


def _break(data, change):
    change(data)
    return data


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["relations"][0].update(pairs=[["Machine", "Hall"]]), "Hall"),
        (lambda d: d["types"][0].update(name="machine"), "no valid type name"),
        (lambda d: d["types"][0].update(name="Chunk"), "content layer"),
        (lambda d: d["types"][1].update(name="Machine"), "exist twice"),
        (lambda d: d["types"][0].update(key="serial"), "not one of its attributes"),
        (lambda d: d["types"][0].update(within="Machine"), "owner"),
        (lambda d: d["types"][0].update(parent="Thing"), "parent"),
        (lambda d: d["types"][0].update(pattern="("), "wrong pattern"),
        (lambda d: d["types"][0].update(colour="red"), "colour"),
        (lambda d: d["relations"][0].update(name="located"), "relation name"),
        (lambda d: d["relations"][0].update(name="MENTIONS"), "content layer"),
        (
            lambda d: d["types"][0]["attributes"].append(
                {"name": "description", "type": "text"}
            ),
            "description",
        ),
        (
            lambda d: d["types"][0]["attributes"].append(
                {"name": "class", "type": "text"}
            ),
            "field name",
        ),
        (lambda d: d["types"][0].update(name="EntityCommunity"), "content layer"),
        (lambda d: d["relations"][0].update(name="HAS_ELEMENT"), "content layer"),
        (lambda d: d["relations"][0].update(document_relation="owns"), "annex_of"),
        (
            lambda d: d.update(
                metadata=[
                    {"name": "valid_to", "type": "text", "applies_to": ["document"]}
                ]
            ),
            "valid_to needs the type date",
        ),
        (lambda d: d.update(main="Hall"), "main type"),
        (lambda d: d.update(id="Bad Id"), "id"),
        (
            lambda d: d["questions"][0].update(paths=[["Room", "OWNS", "Machine"]]),
            "there is no Room OWNS Machine",
        ),
        (
            lambda d: d["questions"][0].update(paths=[["Room", "LOCATED_IN"]]),
            "incomplete path",
        ),
    ],
)
def test_rejects_a_wrong_file_and_names_the_error(data, write, change, message) -> None:
    path = write(_break(data, change))

    with pytest.raises(OntologyError, match=message):
        load_ontology(path)


def test_a_path_may_go_against_the_direction_and_use_a_child_type(data, write) -> None:
    data["types"].append(
        {
            "id": "t3",
            "name": "Hall",
            "parent": "Room",
            "label": {"en": "Hall"},
            "definition": "A large room.",
            "status": "agreed",
        }
    )
    data["questions"][0]["paths"] = [["Hall", "LOCATED_IN", "Machine"]]

    ontology = load_ontology(write(data))

    assert ontology.labels_of("Hall") == ["Entity", "Room", "Hall"]


def test_rejects_invalid_yaml(tmp_path) -> None:
    path = tmp_path / "o.yaml"
    path.write_text("types: [", encoding="utf-8")

    with pytest.raises(OntologyError, match="not valid YAML"):
        load_ontology(path)


def test_reports_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(OntologyError, match="cannot be read"):
        load_ontology(tmp_path / "none.yaml")


@pytest.mark.parametrize("names", ["_RUNIC_FIELDS", "_RUNIC_TYPES", "_RUNIC_RELATIONS"])
def test_the_reserved_names_are_those_of_runic(names: str) -> None:
    assert getattr(domain, names) == getattr(runic_file, names)


def test_a_relation_can_also_be_one_between_documents(data, write, tmp_path) -> None:
    data["relations"][0]["document_relation"] = "annex_of"

    ontology = load_ontology(write(data))

    copy = tmp_path / "copy.yaml"
    copy.write_text(dump_ontology(ontology), encoding="utf-8")
    assert load_ontology(copy).relations[0].document_relation == "annex_of"
    assert runic_file.load_ontology(copy).document_relations() == {
        "LOCATED_IN": "annex_of"
    }


def test_a_file_without_document_relations_keeps_its_digest(data, write) -> None:
    ontology = load_ontology(write(data))

    assert "document_relation" not in ontology.model_dump_json(by_alias=True)


@pytest.mark.parametrize("word", ["chunk", "passage"])
def test_metadata_applies_to_chunks_with_the_new_and_the_old_word(
    data, write, word
) -> None:
    data["metadata"] = [{"name": "customer", "type": "text", "applies_to": [word]}]

    path = write(data)

    assert load_ontology(path).metadata[0].applies_to == [word]
    assert runic_file.load_ontology(path).metadata[0].applies_to == ["chunk"]
