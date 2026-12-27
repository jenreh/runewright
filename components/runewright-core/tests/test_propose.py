import asyncio
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import BaseModel
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from runewright import cli
from runewright.evidence import Evidence
from runewright.ontology import Question, find_problems, load_ontology
from runewright.proposing import ProposalError, propose
from runewright.proposing.domain import Plan, RelationsAnswer
from typer.testing import CliRunner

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


class Fake:
    name = "fake"

    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []

    async def ask[T: BaseModel](
        self, instructions: str, text: str, output_type: type[T], run: int
    ) -> T | None:
        self.asked.append((output_type.__name__, text))
        answer = _answer(output_type.__name__, instructions, text)
        return output_type.model_validate(answer)


def test_two_documents_give_a_checked_draft() -> None:
    model = Fake()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    ontology = result.ontology
    assert [t.name for t in ontology.types] == ["Pump", "Room"]
    assert [a.name for a in ontology.types[0].attributes] == ["tag", "pressure"]
    assert ontology.main == "Pump"
    assert [f for f in find_problems(ontology) if f.severity == "error"] == []
    assert result.subjects["manual"].aliases == ["the pump"]
    assert result.tables["t1"].kind == "pump"
    assert result.support["Pump"] == ["p1", "t1"]
    assert result.support["LOCATED_IN"] == ["p1"]


def test_the_model_sees_the_subject_and_the_note() -> None:
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    asked = dict(reversed(model.asked))
    assert "Pump P-1 manual" in asked["SubjectAnswer"]
    assert "P-1" in asked["PassageAnswer"]


def test_a_table_is_mapped_three_times_and_only_until_confirmed() -> None:
    model = Fake()
    first = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))
    assert [s for s, _ in model.asked].count("TableAnswer") == 3

    again = Fake()
    confirmed = {"t1": first.tables["t1"].model_copy(update={"confirmed": True})}
    asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, again, tables=confirmed))

    assert "TableAnswer" not in [s for s, _ in again.asked]


@pytest.mark.parametrize("kind", ["parts_list", "room_label"])
def test_the_tables_of_drawings_are_mapped_like_other_tables(kind: str) -> None:
    records = [*RECORDS[:2], RECORDS[2].model_copy(update={"kind": kind})]

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, records, Fake()))

    assert result.tables["t1"].kind == "pump"


def test_questions_are_needed() -> None:
    with pytest.raises(ProposalError, match="question"):
        asyncio.run(propose("demo", ["en"], [], RECORDS, Fake()))


def test_a_model_without_a_valid_draft_is_reported() -> None:
    class Silent(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            return None

    with pytest.raises(ProposalError, match="draft"):
        asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Silent()))


# ── Command line ───────────────────────────────────────────────────────────


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    def answer(messages: list[Any], info: AgentInfo) -> ModelResponse:
        tool = info.output_tools[0]
        schema = tool.parameters_json_schema["title"]
        text = messages[-1].parts[-1].content
        reply = _answer(schema, info.instructions or "", text)
        return ModelResponse(parts=[ToolCallPart(tool.name, reply)])

    model = FunctionModel(answer, model_name="fake")
    monkeypatch.setattr(cli, "build_model", lambda *_: (model, "fake"))
    monkeypatch.chdir(tmp_path)
    assert (
        CliRunner().invoke(cli.app, ["new", "demo", "--customer-agreed"]).exit_code == 0
    )
    folder = tmp_path / "demo"
    monkeypatch.chdir(folder)
    content = yaml.safe_load((folder / "runewright.yaml").read_text())
    content["questions"] = [q.model_dump() for q in QUESTIONS]
    (folder / "runewright.yaml").write_text(yaml.safe_dump(content))
    lines = [r.model_dump_json() + "\n" for r in RECORDS]
    (folder / "evidence.jsonl").write_text("".join(lines))
    return folder


def test_propose_writes_the_draft_and_its_sources(project: Path) -> None:
    result = CliRunner().invoke(cli.app, ["propose"])

    assert result.exit_code == 0, result.output
    assert "2 types, 1 relations" in result.output
    assert load_ontology(project / "ontology.yaml").id == "demo"
    subjects = yaml.safe_load((project / "subjects.yaml").read_text())
    assert subjects["manual"]["name"] == "P-1"
    assert (project / "tables.yaml").exists()
    assert yaml.safe_load((project / "support.yaml").read_text())["Room"] == ["p1"]


def test_a_draft_is_not_overwritten_unasked(project: Path) -> None:
    (project / "ontology.yaml").write_text("kept")

    refused = CliRunner().invoke(cli.app, ["propose"])
    forced = CliRunner().invoke(cli.app, ["propose", "--force"])

    assert refused.exit_code == 1
    assert "--force" in refused.output
    assert forced.exit_code == 0, forced.output


def test_confirmed_subjects_are_kept(project: Path) -> None:
    mine = {"manual": {"name": "Booster", "confirmed": True}}
    (project / "subjects.yaml").write_text(yaml.safe_dump(mine))

    result = CliRunner().invoke(cli.app, ["propose"])

    assert result.exit_code == 0, result.output
    subjects = yaml.safe_load((project / "subjects.yaml").read_text())
    assert subjects["manual"]["name"] == "Booster"


def test_propose_needs_a_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli.app, ["propose"])

    assert result.exit_code == 1
    assert "runewright new" in result.output


# ── Rules of the loop ──────────────────────────────────────────────────────


def test_reading_stops_when_two_batches_add_no_kind() -> None:
    many = [
        Evidence(
            id=f"{d}{i:03}",
            document_id=d,
            kind="prose",
            text="Pump P-1 stands in room R-2.",
        )
        for d in "ab"
        for i in range(125)
    ]
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, many, model))

    assert [s for s, _ in model.asked].count("PassageAnswer") == 150


def test_the_error_of_a_draft_is_sent_back_to_the_model() -> None:
    class Forgetful(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if output_type.__name__ == "RelationsAnswer" and run == 0:
                return answer.model_copy(update={"paths": []})
            return answer

    model = Forgetful()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    second = [t for s, t in model.asked if s == "RelationsAnswer"][1]
    assert "q1: no path through the graph" in second
    assert result.ontology.questions[0].paths


def test_a_name_that_is_not_shared_marks_the_type() -> None:
    class Local(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            if output_type.__name__ == "Identity":
                return output_type.model_validate({"answer": "each_has_its_own"})
            answer = await super().ask(instructions, text, output_type, run)
            if output_type.__name__ == "RelationsAnswer":
                return answer.model_copy(update={"main": "Room"})
            return answer

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Local()))

    assert result.ontology.types[0].within == "Room"


def test_a_repair_is_kept_if_it_raises_the_score() -> None:
    class Narrow(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if output_type.__name__ == "Plan" and "Draft:" not in text:
                return answer.model_copy(update={"types": answer.types[:1]})
            return answer

    model = Narrow()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    repairs = [t for s, t in model.asked if s == "Plan" and "Draft:" in t]
    assert "room |" in repairs[0]
    assert [t.name for t in result.ontology.types] == ["Pump", "Room"]


# ── What the first run with a real model showed ────────────────────────────


@pytest.mark.parametrize("answer", [Plan, RelationsAnswer])
def test_no_answer_has_a_field_with_free_keys(answer: type[BaseModel]) -> None:
    """A hosted model in strict mode can only return such a field empty."""
    schema = answer.model_json_schema()

    for part in [schema, *schema["$defs"].values()]:
        for name, field in part["properties"].items():
            assert not isinstance(field.get("additionalProperties"), dict), name


def test_a_path_names_its_question_by_a_closed_choice() -> None:
    class Looking(Fake):
        choices: list[str]

        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            if output_type.__name__ == "RelationsAnswer":
                part = output_type.model_json_schema()["$defs"]["PathPlan"]
                self.choices = part["properties"]["question"].get("enum", [])
            return await super().ask(instructions, text, output_type, run)

    second = Question(id="q2", text="Where is a room?", priority="should")
    model = Looking()

    asyncio.run(propose("demo", ["en"], [*QUESTIONS, second], RECORDS, model))

    assert model.choices == ["q1", "q2"]


def test_the_identity_question_shows_the_passages_with_the_name() -> None:
    intro = Evidence(
        id="a0", document_id="manual", kind="prose", text="Read this first."
    )
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, [intro, *RECORDS], model))

    asked = next(t for s, t in model.asked if s == "Identity" and "Name: P-1" in t)
    passages = [line for line in asked.splitlines() if line.startswith("Passage")]
    assert len(passages) == 2
    assert all("P-1" in line for line in passages)


def test_an_attribute_that_no_document_has_is_dropped() -> None:
    class Inventive(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if output_type.__name__ == "Details" and "type Pump" in text:
                made_up = answer.attributes[0].model_copy(
                    update={"name": "serial_number"}
                )
                return answer.model_copy(
                    update={"attributes": [*answer.attributes, made_up]}
                )
            return answer

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Inventive()))

    assert [a.name for a in result.ontology.types[0].attributes] == ["tag", "pressure"]


def test_an_attribute_with_a_renamed_column_keeps_its_source() -> None:
    """runic uses "type" itself, so the attribute gets another name."""

    class Typed(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            name = output_type.__name__
            answer = await super().ask(instructions, text, output_type, run)
            if name == "TableAnswer":
                tag, pressure = answer.columns
                renamed = pressure.model_copy(update={"name": "type"})
                return answer.model_copy(update={"columns": [tag, renamed]})
            if name == "Details" and "type Pump" in text:
                first, second = answer.attributes
                renamed = second.model_copy(update={"name": "type"})
                return answer.model_copy(update={"attributes": [first, renamed]})
            return answer

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Typed()))

    assert result.support["Pump.pump_type"] == ["t1"]
