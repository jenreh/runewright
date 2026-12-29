"""Which model a project gets, and where its answers are kept."""

from pathlib import Path

import pytest
from pydantic import ValidationError
from runewright.models import ModelError
from runewright_runs.backend.connection import Models
from runewright_runs.configuration import RunsConfig


def _models(folder: Path, **settings: object) -> Models:
    return Models(RunsConfig.model_validate({"folder": folder, **settings}))


LOCAL = {"local_model": "gemma", "local_url": "http://127.0.0.1:8000/v1"}


def test_each_profile_has_its_model(tmp_path) -> None:
    assert _models(tmp_path, **LOCAL).names == {
        "cloud": "anthropic:claude-haiku-5-5",
        "local": "gemma@http://127.0.0.1:8000/v1",
    }


def test_a_profile_without_a_model_has_no_name(tmp_path) -> None:
    assert _models(tmp_path).names["local"] == ""


def test_a_local_project_never_sends_text_to_another_computer(tmp_path) -> None:
    settings = LOCAL | {"local_url": "https://models.example.com/v1"}
    with pytest.raises(ModelError, match="not an allowed address"):
        _models(tmp_path, **settings)

    allowed = settings | {"local_hosts": ["models.example.com"]}
    assert "models.example.com" in _models(tmp_path, **allowed).names["local"]


def test_the_answers_of_a_project_are_kept_apart(tmp_path) -> None:
    models = _models(tmp_path, **LOCAL)
    for project in (7, 8):
        models.connect("local", project)._store.put("key", "{}")  # noqa: SLF001

    models.delete_project(7)
    models.delete_project(7)

    assert [folder.name for folder in tmp_path.iterdir()] == ["8"]


def test_a_variable_of_the_computer_does_not_move_the_answers(monkeypatch) -> None:
    monkeypatch.setenv("FOLDER", "/somewhere")
    assert RunsConfig().folder == Path(".runewright/runs")

    monkeypatch.setenv("APP_RUNS_FOLDER", "/data/runs")
    assert RunsConfig().folder == Path("/data/runs")


@pytest.mark.parametrize("limit", [0, -1])
def test_a_limit_must_be_more_than_nothing(limit) -> None:
    with pytest.raises(ValidationError):
        RunsConfig(cost_limit=limit)
