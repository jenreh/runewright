"""The app connects the documents with their settings."""

from collections.abc import Sequence
from pathlib import Path

import pytest
from appkit_commons.registry import service_registry
from fastapi import FastAPI
from runewright_documents import DocumentService
from runewright_documents.configuration import DocumentsConfig

from app.app import _initialize_services, app
from app.configuration import configure


def test_the_app_registers_the_service_for_documents() -> None:
    assert isinstance(service_registry().get(DocumentService), DocumentService)


def test_the_files_are_not_in_a_public_folder() -> None:
    folder = configure().app.documents.folder.resolve()

    for public in ("uploaded_files", "assets", ".web"):
        assert not folder.is_relative_to(Path(public).resolve())


def test_a_variable_of_the_computer_does_not_move_the_files(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FOLDER", "/somewhere")
    assert DocumentsConfig().folder == Path(".runewright/documents")

    monkeypatch.setenv("APP_DOCUMENTS_FOLDER", "/data/documents")
    assert DocumentsConfig().folder == Path("/data/documents")


def test_a_deleted_project_takes_its_files_along(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from runewright_projects import ProjectService

    registered = service_registry()._instances
    for service in (ProjectService, DocumentService):
        monkeypatch.setitem(registered, service, registered[service])
    monkeypatch.setattr(configure().app.documents, "folder", tmp_path)
    (tmp_path / "7").mkdir()

    _initialize_services()
    registered[ProjectService]._before_delete(7)

    assert not (tmp_path / "7").exists()


def test_the_route_for_files_is_part_of_the_app() -> None:
    transformers = app.api_transformer
    assert isinstance(transformers, Sequence)
    api = transformers[0]
    assert isinstance(api, FastAPI)
    paths = api.openapi()["paths"]

    assert "/api/projects/{project_slug}/documents/{document_id}/file" in paths
