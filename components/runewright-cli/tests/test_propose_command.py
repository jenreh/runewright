from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from runewright.ontology import load_ontology
from runewright_cli import main
from typer.testing import CliRunner

from tests.support.proposing import QUESTIONS, RECORDS, _answer


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    def answer(messages: list[Any], info: AgentInfo) -> ModelResponse:
        tool = info.output_tools[0]
        schema = tool.parameters_json_schema["title"]
        text = messages[-1].parts[-1].content
        reply = _answer(schema, info.instructions or "", text)
        return ModelResponse(parts=[ToolCallPart(tool.name, reply)])

    model = FunctionModel(answer, model_name="fake")
    monkeypatch.setattr(main, "build_model", lambda *_: (model, "fake"))
    monkeypatch.chdir(tmp_path)
    assert (
        CliRunner().invoke(main.app, ["new", "demo", "--customer-agreed"]).exit_code
        == 0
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
    result = CliRunner().invoke(main.app, ["propose"])

    assert result.exit_code == 0, result.output
    assert "2 types, 1 relations" in result.output
    assert load_ontology(project / "ontology.yaml").id == "demo"
    subjects = yaml.safe_load((project / "subjects.yaml").read_text())
    assert subjects["manual"]["name"] == "P-1"
    assert (project / "tables.yaml").exists()
    assert yaml.safe_load((project / "support.yaml").read_text())["Room"] == ["p1"]


def test_a_draft_is_not_overwritten_unasked(project: Path) -> None:
    (project / "ontology.yaml").write_text("kept")

    refused = CliRunner().invoke(main.app, ["propose"])
    forced = CliRunner().invoke(main.app, ["propose", "--force"])

    assert refused.exit_code == 1
    assert "--force" in refused.output
    assert forced.exit_code == 0, forced.output


def test_confirmed_subjects_are_kept(project: Path) -> None:
    mine = {"manual": {"name": "Booster", "confirmed": True}}
    (project / "subjects.yaml").write_text(yaml.safe_dump(mine))

    result = CliRunner().invoke(main.app, ["propose"])

    assert result.exit_code == 0, result.output
    subjects = yaml.safe_load((project / "subjects.yaml").read_text())
    assert subjects["manual"]["name"] == "Booster"


def test_propose_needs_a_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main.app, ["propose"])

    assert result.exit_code == 1
    assert "runewright new" in result.output


def test_the_number_of_passages_can_be_limited(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    given: list[int | None] = []

    async def propose(*_: Any, passages: int | None, **__: Any) -> None:
        given.append(passages)
        raise main.ProposalError("stopped here")

    monkeypatch.setattr(main, "propose", propose)

    CliRunner().invoke(main.app, ["propose", "--passages", "400"])
    CliRunner().invoke(main.app, ["propose"])
    refused = CliRunner().invoke(main.app, ["propose", "--passages", "0"])

    assert given == [400, None]
    assert refused.exit_code == 2
