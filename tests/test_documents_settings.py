"""The app connects the documents with their settings."""

from collections.abc import Sequence
from pathlib import Path

import pytest
from appkit_commons.registry import service_registry
from fastapi import FastAPI
from runewright_documents.configuration import DocumentsConfig
from runewright_projects import ProjectService
from runewright_runs.configuration import RunsConfig

from runewright_app.alone import configure
from runewright_app.configuration import RunewrightConfig
from runewright_app.main import app
from runewright_app.services import register_services


def test_the_files_are_not_in_a_public_folder() -> None:
    folder = configure().documents.folder

    for public in ("uploaded_files", "assets", ".web"):
        assert not folder.is_relative_to(Path(public).resolve())


def test_the_files_stay_where_they_were_before() -> None:
    settings = configure()

    assert settings.documents.folder == Path(".runewright/documents").resolve()
    assert settings.runs.folder == Path(".runewright/runs").resolve()


def test_a_folder_can_be_anywhere(tmp_path: Path) -> None:
    volume = tmp_path / "volume"
    settings = RunewrightConfig(documents=DocumentsConfig(folder=volume))

    below = settings.below(tmp_path / "data")

    assert below.documents.folder == volume
    assert below.runs.folder == tmp_path / "data/runs"


def test_a_variable_of_the_computer_does_not_move_the_files(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FOLDER", "/somewhere")
    assert DocumentsConfig().folder == Path("documents")

    monkeypatch.setenv("APP_DOCUMENTS_FOLDER", "/data/documents")
    assert DocumentsConfig().folder == Path("/data/documents")


def test_a_deleted_project_takes_its_files_along(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    registry = service_registry()
    monkeypatch.setattr(registry, "_instances", dict(registry._instances))
    (tmp_path / "7").mkdir()

    register_services(
        RunewrightConfig(
            documents=DocumentsConfig(folder=tmp_path),
            runs=RunsConfig(folder=tmp_path / "runs"),
        )
    )
    registry.get(ProjectService)._before_delete(7)

    assert not (tmp_path / "7").exists()


def test_the_route_for_files_is_part_of_the_app() -> None:
    transformers = app.api_transformer
    assert isinstance(transformers, Sequence)
    api = transformers[0]
    assert isinstance(api, FastAPI)
    paths = api.openapi()["paths"]

    assert "/api/projects/{project_slug}/documents/{document_id}/file" in paths
