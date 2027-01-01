"""The database, the people and the session of the tests, and the runs."""

from collections.abc import AsyncIterator, Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from appkit_commons.registry import service_registry
from runewright_models import ModelService
from runewright_projects import Sessions
from runewright_runs import RunService
from runewright_runs.backend.jobs import Jobs
from runewright_runs.backend.models import Job
from runewright_runs.backend.queue import RunQueue
from runewright_runs.backend.worker import RunWorker
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine

from tests.support.projects import (  # noqa: F401
    Clock,
    clock,
    new_project,
    open_database,
    projects,
    signed_in,
    slug,
    users,
)
from tests.support.runs import HAIKU, OWN, Documents, StandIn


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Sessions]:
    """An empty database in a file, because a worker opens several sessions at once.

    A session waits until the one before it is done. This is stricter than Postgres,
    where only sessions with the same run wait.
    """
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")

    @event.listens_for(engine.sync_engine, "connect")
    def _begin_ourselves(connection: Any, _: object) -> None:
        connection.isolation_level = None
        connection.execute("PRAGMA synchronous = OFF")
        connection.execute("PRAGMA foreign_keys = ON")

    @event.listens_for(engine.sync_engine, "begin")
    def _lock(connection: Any) -> None:
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    async with open_database(engine) as sessions:
        yield sessions


@pytest.fixture
def documents() -> Documents:
    return Documents()


@pytest.fixture
def model() -> StandIn:
    return StandIn()


@pytest.fixture
async def models(database: Sessions) -> ModelService:
    """One model on this computer and one of a provider."""
    service = ModelService(session=database)
    for entry in (OWN, HAIKU):
        await service.save(entry)
    return service


@pytest.fixture
def runs(  # noqa: PLR0917
    database: Sessions,
    models: ModelService,
    documents: Documents,
    projects,  # noqa: ANN001, F811
    clock: Clock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> RunService:
    service = RunService(
        documents,
        names=projects.names,
        models=models,
        cost_limit=5,
        session=database,
        clock=clock,
    )
    registered = service_registry()._instances  # noqa: SLF001
    monkeypatch.setitem(registered, RunService, service)
    return service


@pytest.fixture
def queue(database: Sessions, clock: Clock) -> RunQueue:  # noqa: F811
    return RunQueue(session=database, clock=clock)


@pytest.fixture
def forgotten() -> list[int]:
    """The projects whose stored answers were deleted by a worker."""
    return []


@pytest.fixture
def worker(
    queue: RunQueue, documents: Documents, model: StandIn, forgotten: list[int]
) -> Callable[..., RunWorker]:
    """Builds a worker that reads one passage after the other."""

    def _worker(name: str = "one", *, at_once: int = 1, **options: float) -> RunWorker:
        class Models:
            async def connect(
                self,
                job: Job,  # noqa: ARG002
                on_cost: Callable[[Decimal], None],
            ) -> StandIn:
                model.on_cost = on_cost
                return model

            def delete_project(self, project_id: int) -> None:
                forgotten.append(project_id)

        jobs = Jobs(queue, documents, Models(), at_once=at_once)
        return RunWorker(queue, jobs, name, **options)

    return _worker
