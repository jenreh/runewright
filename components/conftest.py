import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic_ai import models
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

EXAMPLES = Path(__file__).parents[1] / "examples"


def _minimal() -> dict[str, Any]:
    """A small valid ontology: machines that stand in rooms."""
    label = {"en": "x"}
    return {
        "format": "runewright/1",
        "id": "test",
        "version": "0.1.0",
        "questions": [
            {
                "id": "q1",
                "text": "Which machines stand in a room?",
                "priority": "must",
                "paths": [["Machine", "LOCATED_IN", "Room"]],
            }
        ],
        "types": [
            {
                "id": "t1",
                "name": "Machine",
                "label": label,
                "definition": "A machine with a tag.",
                "not": "A part is not a machine.",
                "examples": ["pump P-1"],
                "key": "tag",
                "attributes": [
                    {"name": "tag", "type": "text"},
                    {"name": "pressure", "type": "number", "unit": "bar"},
                ],
                "status": "agreed",
            },
            {
                "id": "t2",
                "name": "Room",
                "label": label,
                "definition": "A room.",
                "status": "proposed",
            },
        ],
        "relations": [
            {
                "id": "r1",
                "name": "LOCATED_IN",
                "label": label,
                "pairs": [["Machine", "Room"]],
                "definition": "The source is inside the target.",
                "status": "agreed",
            }
        ],
    }


@pytest.fixture
def data() -> dict[str, Any]:
    return _minimal()


@pytest.fixture
def write(tmp_path: Path) -> Callable[..., Path]:
    def _write(content: dict[str, Any], name: str = "o.yaml") -> Path:
        path = tmp_path / name
        path.write_text(yaml.safe_dump(content), encoding="utf-8")
        return path

    return _write


@pytest.fixture
def examples() -> Path:
    return EXAMPLES


@pytest.fixture(autouse=True)
def _no_real_model_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    """A test that reaches a real model fails instead of sending text away."""
    monkeypatch.setattr(models, "ALLOW_MODEL_REQUESTS", False)


class FakeModel:
    """Answers each passage with a fixed extraction, chosen by a word in it."""

    def __init__(self, answers: dict[str, Any]) -> None:
        self.answers = answers
        self.calls: list[tuple[str, str]] = []
        self.messages: list[Any] = []  # of the last call
        self.model = FunctionModel(self._answer, model_name="fake")

    def _answer(self, messages: list[Any], info: AgentInfo) -> ModelResponse:
        text = messages[-1].parts[-1].content
        self.calls.append((info.instructions or "", text))
        self.messages = messages
        # A follow-up question comes after the passage
        passage = messages[0].parts[0].content
        answer = next((a for word, a in self.answers.items() if word in passage), None)
        if answer is None:
            return ModelResponse(parts=[TextPart("I cannot read this.")])
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, answer)])


def thing(name: str, type_: str, quote: str, **values: str) -> dict[str, Any]:
    attributes = [{"name": k, "value": v} for k, v in values.items()]
    return {"name": name, "type": type_, "attributes": attributes, "quote": quote}


def relation(source: str, rel: str, target: str, quote: str) -> dict[str, Any]:
    return {"source": source, "rel_type": rel, "target": target, "quote": quote}


ROOM_TEXT = "Pump P-1 stands in room R-2."


@pytest.fixture
def fake() -> FakeModel:
    answer = {
        "entities": [
            thing("P-1", "Machine", "Pump P-1", pressure="16 bar"),
            thing("R-2", "Room", "room R-2"),
        ],
        "relations": [relation("P-1", "LOCATED_IN", "R-2", ROOM_TEXT)],
    }
    return FakeModel({"P-1": answer})


@pytest.fixture
def records() -> list[dict[str, Any]]:
    return [
        {"id": "e1", "document_id": "d1", "kind": "prose", "text": ROOM_TEXT},
    ]


@pytest.fixture
def marks() -> dict[str, Any]:
    return {
        "passages": [
            {
                "record": "e1",
                "half": "improve",
                "things": [
                    {"name": "P-1", "type": "Machine"},
                    {"name": "R-2", "type": ["Room"]},
                ],
                "relations": [
                    {"source": "P-1", "relation": "LOCATED_IN", "target": "R-2"}
                ],
            }
        ]
    }


@pytest.fixture
def test_files(
    tmp_path: Path,
    data: dict[str, Any],
    records: list[dict[str, Any]],
    marks: dict[str, Any],
    write: Callable[..., Path],
) -> tuple[Path, Path, Path]:
    evidence = tmp_path / "evidence.jsonl"
    evidence.write_text("".join(json.dumps(r) + "\n" for r in records), "utf-8")
    return write(data), evidence, write(marks, "testset.yaml")
