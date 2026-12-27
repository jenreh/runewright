import copy

from runewright.ontology import diff_ontologies, load_ontology


def _diff(old, new, write):
    changes = diff_ontologies(
        load_ontology(write(old, "old.yaml")), load_ontology(write(new, "new.yaml"))
    )
    return [(c.action, c.kind, c.name, c.needs_reading) for c in changes]


def test_no_changes(data, write) -> None:
    assert _diff(data, data, write) == []


def test_a_renamed_type_is_told_apart_by_its_id(data, write) -> None:
    new = copy.deepcopy(data)
    new["types"][0]["name"] = "Equipment"
    new["relations"][0]["pairs"] = [["Equipment", "Room"]]
    new["questions"][0]["paths"] = [["Equipment", "LOCATED_IN", "Room"]]

    assert _diff(data, new, write) == [("renamed", "type", "Equipment", False)]


def test_added_and_removed_items(data, write) -> None:
    new = copy.deepcopy(data)
    new["types"].append(
        {
            "id": "t3",
            "name": "Person",
            "label": {"en": "Person"},
            "definition": "A person.",
            "status": "agreed",
        }
    )
    new["relations"] = []
    new["questions"] = []

    assert _diff(data, new, write) == [
        ("added", "type", "Person", True),
        ("removed", "relation", "LOCATED_IN", False),
    ]


def test_a_changed_definition_or_new_pair_needs_a_new_reading(data, write) -> None:
    new = copy.deepcopy(data)
    new["types"][1]["definition"] = "A room or hall."
    new["relations"][0]["pairs"].append(["Room", "Room"])

    assert _diff(data, new, write) == [
        ("changed", "type", "Room", True),
        ("changed", "relation", "LOCATED_IN", True),
    ]


def test_a_changed_label_needs_no_new_reading(data, write) -> None:
    new = copy.deepcopy(data)
    new["types"][1]["label"] = {"en": "Hall"}

    assert _diff(data, new, write) == [("changed", "type", "Room", False)]


def test_a_renamed_type_with_a_new_definition_is_both(data, write) -> None:
    new = copy.deepcopy(data)
    new["types"][1].update(name="Hall", definition="A hall.")
    new["relations"][0]["pairs"] = [["Machine", "Hall"]]
    new["questions"] = []

    assert _diff(data, new, write) == [
        ("renamed", "type", "Hall", False),
        ("changed", "type", "Hall", True),
    ]
