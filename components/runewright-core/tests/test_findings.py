import pytest
from runewright.ontology import find_problems, load_ontology


def _codes(data, write):
    return {(f.severity, f.code) for f in find_problems(load_ontology(write(data)))}


def test_a_sound_ontology_has_no_findings(data, write) -> None:
    assert _codes(data, write) == set()


@pytest.mark.parametrize(
    "name", ["pump-station", "sick-manuals", "majorel-policies", "stulz-climate"]
)
def test_the_finished_examples_have_no_errors(name, examples) -> None:
    findings = find_problems(load_ontology(examples / f"{name}.ontology.yaml"))

    assert [f.message for f in findings if f.severity == "error"] == []


def test_type_without_a_relation(data, write) -> None:
    data["types"].append(
        {
            "id": "t3",
            "name": "Person",
            "label": {"en": "Person"},
            "definition": "A person.",
            "status": "proposed",
        }
    )

    assert _codes(data, write) == {("error", "type_without_relation")}


def test_relation_that_no_path_uses(data, write) -> None:
    data["relations"].append(
        {
            "id": "r2",
            "name": "FEEDS",
            "label": {"en": "feeds"},
            "pairs": [["Machine", "Machine"]],
            "definition": "The source feeds the target.",
            "status": "proposed",
        }
    )

    assert _codes(data, write) == {("warning", "relation_without_path")}


def test_must_question_without_a_path(data, write) -> None:
    data["questions"].append({"id": "q2", "text": "?", "priority": "must"})

    assert _codes(data, write) == {("error", "question_without_path")}


def test_more_than_two_levels(data, write) -> None:
    for name, parent in [("Hall", "Room"), ("Bay", "Hall")]:
        data["types"].append(
            {
                "id": name,
                "name": name,
                "parent": parent,
                "label": {"en": name},
                "definition": "A part.",
                "status": "agreed",
            }
        )

    assert _codes(data, write) == {("error", "hierarchy_too_deep")}


def test_warns_about_too_many_types(data, write) -> None:
    data["types"] += [
        {
            "id": f"x{i}",
            "name": f"Kind{i}",
            "parent": "Room",
            "label": {"en": "k"},
            "definition": "A kind of room.",
            "status": "agreed",
        }
        for i in range(14)
    ]

    assert _codes(data, write) == {("warning", "too_many_types")}
