"""The app connects the runs with the documents, the settings and the worker."""

import subprocess
import sys
from pathlib import Path

import pytest
from appkit_commons.database.configuration import DatabaseConfig
from appkit_commons.registry import service_registry
from pydantic import SecretStr
from runewright_documents import DocumentEntity, DocumentService, RecordEntity
from runewright_documents.configuration import DocumentsConfig
from runewright_models import ModelService
from runewright_projects import ProjectService
from runewright_runs import RunService
from runewright_runs.configuration import RunsConfig

from tests.support.projects import (  # noqa: F401
    clock,
    database,
    new_project,
    projects,
    slug,
    users,
)

from runewright_app import worker
from runewright_app.alone import configure
from runewright_app.configuration import RunewrightConfig
from runewright_app.runs import ProjectDocuments, _names
from runewright_app.services import register_services, services


def _record(number: int, kind: str, text: str) -> dict:
    return {
        "id": f"r{number}",
        "document_id": "3f2a.pdf",
        "page": number,
        "kind": kind,
        "text": text,
    }


@pytest.fixture
async def manuals(database, slug) -> list[int]:  # noqa: F811
    """Two manuals with the same name, one of them with text."""
    async with database() as session:
        manuals = [
            DocumentEntity(
                project_id=1,
                name="manual.pdf",
                type="pdf",
                ending=".pdf",
                size=1,
                hash=str(number),
                status=status,
                pages=len(kinds),
                page_kinds=kinds,
                languages=languages,
                subject="Pump P-1",
                is_subject_confirmed=number == 1,
            )
            for number, status, kinds, languages in (
                (1, "read", ["pp", "pt", "f"], ["en"]),
                (2, "waiting", [], ["de", "en"]),
            )
        ]
        session.add_all(manuals)
        await session.flush()
        session.add_all(
            RecordEntity(
                document_id=manuals[0].id, page=1, record=_record(number, kind, text)
            )
            for number, kind, text in (
                (1, "prose", "Pump P-1 runs."),
                (2, "prose", "It is old."),
                (3, "table", "Tag | Pressure"),
            )
        )
        return [manual.id for manual in manuals]


async def test_a_run_gets_the_documents_of_its_project(
    database,  # noqa: F811
    manuals,
) -> None:
    async with database() as session:
        first, second = await ProjectDocuments().find(session, 1)
        characters = await ProjectDocuments().count_characters(session, 1)
        assert not await ProjectDocuments().find(session, 2)

    assert (first.id, second.id) == tuple(manuals)
    assert (first.passages, first.tables, first.figures) == (3, 1, 1)
    assert characters == {first.id: len("Pump P-1 runs.It is old.")}
    assert (first.language, second.language) == ("en", "")
    assert (first.is_open, second.is_open) == (False, True)
    assert (first.is_subject_confirmed, first.subject) == (True, "Pump P-1")


async def test_two_documents_with_one_name_stay_apart(
    database,  # noqa: F811
    manuals,
) -> None:
    async with database() as session:
        found = await ProjectDocuments().find(session, 1)
        records = await ProjectDocuments().evidence(session, 1, manuals)
        others = await ProjectDocuments().evidence(session, 2, manuals)

    assert [each.name for each in found] == ["manual.pdf", "manual.pdf (2)"]
    assert {each.document_id for each in records} == {"manual.pdf"}
    assert [each.id for each in records] == ["r1", "r2", "r3"]
    assert others == [], "the documents of another project"


def test_a_number_behind_a_name_is_never_the_name_of_another_file() -> None:
    files = ["a.pdf", "a.pdf", "a.pdf (2)", "a.pdf", "a.pdf (2)"]
    documents = [DocumentEntity(id=n, name=name) for n, name in enumerate(files)]

    assert list(_names(documents).values()) == [
        "a.pdf",
        "a.pdf (3)",
        "a.pdf (2)",
        "a.pdf (4)",
        "a.pdf (2) (2)",
    ]


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> RunewrightConfig:
    """Settings of a server. The services of this process come back afterwards."""
    registry = service_registry()
    monkeypatch.setattr(registry, "_instances", dict(registry._instances))
    return RunewrightConfig(
        documents=DocumentsConfig(folder=tmp_path / "documents"),
        runs=RunsConfig(
            folder=tmp_path, local_hosts=["models.internal"], starts_worker=False
        ),
    )


async def test_the_services_are_ready_while_the_server_runs(settings) -> None:
    async with services(settings):
        for service in (ProjectService, DocumentService, RunService, ModelService):
            assert isinstance(service_registry().get(service), service)


def test_the_app_registers_the_models(settings) -> None:
    """The page and the worker have to allow the same computers."""
    register_services(settings)

    models = service_registry().get(ModelService)
    assert models._local_hosts == ("models.internal",)
    assert service_registry().get(RunService)._models is models


async def test_the_worker_asks_the_models_of_the_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    given = []

    async def nothing(self) -> None:  # noqa: ANN001
        given.append(self._jobs._models)

    monkeypatch.setattr(worker.RunWorker, "run", nothing)
    await worker.main(RunsConfig())

    assert isinstance(given[0]._models, ModelService)


def test_a_deleted_project_takes_the_stored_answers_along(settings) -> None:
    answers = settings.runs.folder / "7"
    answers.mkdir()

    register_services(settings)
    service_registry().get(ProjectService)._before_delete(7)

    assert not answers.exists()


def test_the_answers_are_not_in_a_public_folder() -> None:
    folder = configure().runs.folder

    for public in ("uploaded_files", "assets", ".web"):
        assert not folder.is_relative_to(Path(public).resolve())


def test_the_worker_starts_without_the_web_server() -> None:
    """Otherwise it would need as much memory as a second app."""
    code = "import sys, runewright_app.worker; sys.exit('reflex' in sys.modules)"

    done = subprocess.run([sys.executable, "-c", code], check=False)  # noqa: S603
    assert done.returncode == 0


async def test_the_worker_ends_with_the_program_that_started_it(monkeypatch) -> None:
    parents = iter([1, 1, 2])
    monkeypatch.setattr(worker.os, "getppid", lambda: next(parents))

    await worker.wait_for_parent_to_end(every=0)

    assert next(parents, None) is None


SHOW_SETTINGS = """
from appkit_commons.database.configuration import DatabaseConfig
from appkit_commons.database.configuration import DatabaseConfig
from appkit_commons.registry import service_registry
from pydantic import SecretStr
from runewright_app.worker import read_settings
import sys

runs = read_settings(sys.stdin.buffer.read())
database = service_registry().get(DatabaseConfig)
print(runs.folder, runs.cost_limit, database.name, database.search_path)
print(len(database.encryption_key.get_secret_value()), "reflex" in sys.modules)
"""


def test_the_worker_gets_its_settings_from_the_app(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """In a host, it cannot read them from the files of Runewright."""
    registered = service_registry()._instances
    of_the_host = DatabaseConfig(
        name="from-the-host",
        encryption_key=SecretStr("0123456789"),
        search_path=["public", "runewright"],
    )
    monkeypatch.setitem(registered, DatabaseConfig, of_the_host)
    message = worker.write_settings(RunsConfig(folder=Path("/answers"), cost_limit=7))

    done = subprocess.run(  # noqa: S603
        [sys.executable, "-c", SHOW_SETTINGS],
        input=message,
        capture_output=True,
        check=False,
        cwd=tmp_path,
        env={"PATH": "", "PYTHON_DOTENV_DISABLED": "1", "PYTHONPATH": str(Path.cwd())},
    )

    assert done.returncode == 0, done.stderr.decode()[-2000:]
    assert done.stdout.decode().splitlines() == [
        "/answers 7.0 from-the-host ['public', 'runewright']",
        "10 False",
    ]
