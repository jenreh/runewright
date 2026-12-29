"""Which model a run asks, and where its answers are kept."""

from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.usage import RequestUsage
from runewright.models import ModelError
from runewright_models import ModelEntry, ModelService
from runewright_runs.backend import connection
from runewright_runs.backend.connection import Models
from runewright_runs.backend.models import Job, RunKind
from runewright_runs.configuration import RunsConfig

from tests.support.runs import GATEWAY, HAIKU, OWN


def _job(entry: ModelEntry, profile: str = "local", project: int = 7) -> Job:
    return Job(
        id=1,
        project_id=project,
        project="pump-station",
        kind=RunKind.READ,
        profile=profile,
        model=entry.spec.key,
        languages=["en"],
        questions=[],
        documents=[1],
        passes=1,
        ontology=None,
        subjects={},
        spent=0,
        cost_limit=5,
        seconds=0,
    )


@pytest.fixture
def connected(models: ModelService, tmp_path: Path) -> Models:
    return Models(models, RunsConfig(folder=tmp_path / "answers"))


async def test_a_run_asks_the_model_that_was_chosen(connected) -> None:
    model = await connected.connect(_job(OWN))

    assert model.name == OWN.spec.key


async def test_a_local_project_never_sends_text_to_another_computer(connected) -> None:
    """The dialog does not offer it, but the table could still have it."""
    with pytest.raises(ModelError, match="stay on your own computers"):
        await connected.connect(_job(HAIKU))


async def test_a_model_that_is_switched_off_gets_no_text(connected, models) -> None:
    [own] = await models.offered("local")
    await models.switch(own.id, is_active=False)

    with pytest.raises(ModelError, match="no longer offered"):
        await connected.connect(_job(OWN))


class _Answer(BaseModel):
    word: str


async def test_a_run_pays_the_price_that_was_set(
    connected, models, monkeypatch
) -> None:
    def answer(_, info) -> ModelResponse:
        return ModelResponse(
            parts=[ToolCallPart(info.output_tools[0].name, {"word": "pump"})],
            usage=RequestUsage(input_tokens=1_000_000, output_tokens=100_000),
        )

    await models.save(GATEWAY)
    monkeypatch.setattr(connection, "connect", lambda *_: FunctionModel(answer))
    costs: list[Decimal] = []

    model = await connected.connect(_job(GATEWAY, "cloud"), costs.append)
    await model.ask("Read.", "P-1", _Answer, 0)

    assert costs == [Decimal("1.5")]


async def test_the_answers_of_a_project_are_kept_apart(connected, tmp_path) -> None:
    for project in (7, 8):
        model = await connected.connect(_job(OWN, project=project))
        model._store.put("key", "{}")  # noqa: SLF001

    connected.delete_project(7)
    connected.delete_project(7)

    assert [folder.name for folder in (tmp_path / "answers").iterdir()] == ["8"]


def test_a_variable_of_the_computer_does_not_move_the_answers(monkeypatch) -> None:
    monkeypatch.setenv("FOLDER", "/somewhere")
    assert RunsConfig().folder == Path(".runewright/runs")

    monkeypatch.setenv("APP_RUNS_FOLDER", "/data/runs")
    assert RunsConfig().folder == Path("/data/runs")


@pytest.mark.parametrize("limit", [0, -1])
def test_a_limit_must_be_more_than_nothing(limit) -> None:
    with pytest.raises(ValidationError):
        RunsConfig(cost_limit=limit)
