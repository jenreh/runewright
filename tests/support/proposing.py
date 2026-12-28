"""Two documents, and what a model says about them."""

from typing import Any

from runewright.evidence import Evidence
from runewright.ontology import Question

QUESTIONS = [Question(id="q1", text="Which pumps stand in a room?", priority="must")]


RECORDS = [
    Evidence(
        id="p1",
        document_id="manual",
        kind="prose",
        text="Pump P-1 stands in room R-2.",
    ),
    Evidence(id="n1", document_id="manual", kind="note", text="Pump P-1 manual"),
    Evidence(
        id="t1",
        document_id="list",
        kind="table",
        text="Tag | Pressure\nP-1 | 16",
        data={"header": ["Tag", "Pressure"], "rows": [["P-1", "16"]]},
    ),
]


def _planned(name: str) -> dict[str, Any]:
    return {
        "name": name,
        "labels": [{"language": "en", "text": name}],
        "definition": f"A {name}.",
        "confused_with": "",
        "example": "x",
        "questions": ["q1"],
    }


def _answer(schema: str, instructions: str, text: str) -> dict[str, Any]:
    """What a model that understands the two documents would say."""
    match schema:
        case "SubjectAnswer":
            return {"name": "P-1", "aliases": ["the pump"], "many": False}
        case "PassageAnswer":
            return {
                "things": [
                    {"name": "P-1", "kind": "pump", "quote": "Pump P-1"},
                    {"name": "R-2", "kind": "room", "quote": "room R-2"},
                ],
                "relations": [
                    {
                        "source": "P-1",
                        "relation": "STANDS_IN",
                        "target": "R-2",
                        "quote": text.splitlines()[-1],
                    }
                ],
            }
        case "TableAnswer":
            column = {"unit": "", "target_kind": ""}
            return {
                "layout": "rows_are_things",
                "kind": "pump",
                "columns": [
                    column | {"label": "Tag", "name": "tag", "role": "identifier"},
                    column
                    | {
                        "label": "Pressure",
                        "name": "pressure",
                        "role": "measured_value",
                        "unit": "bar",
                    },
                ],
            }
        case "Plan":
            return {"types": [_planned("Pump"), _planned("Room")]}
        case "Assignment":
            names = {"pump": "Pump", "room": "Room"}
            kinds = [line.split(" | ")[0] for line in text.splitlines()]
            offered = {k: v for k, v in names.items() if f"- {v}:" in instructions}
            return {
                "answers": [
                    {"kind": k, "type": offered.get(k, "Other")}
                    for k in kinds
                    if k in names
                ]
            }
        case "Identity":
            return {"answer": "same_thing"}
        case "Scope":
            return {"answer": "one"}
        case "Details":
            if "type Pump" not in text:
                return {"key": "", "attributes": []}
            return {
                "key": "tag",
                "attributes": [
                    {"name": "tag", "type": "text", "unit": ""},
                    {"name": "pressure", "type": "number", "unit": "bar"},
                ],
            }
        case "RelationsAnswer":
            return {
                "main": "Pump",
                "relations": [
                    {
                        "name": "LOCATED_IN",
                        "labels": [{"language": "en", "text": "stands in"}],
                        "definition": "The source is inside the target.",
                        "pairs": [{"source": "Pump", "target": "Room"}],
                    }
                ],
                "paths": [{"question": "q1", "path": ["Pump", "LOCATED_IN", "Room"]}],
            }
    raise AssertionError(schema)
