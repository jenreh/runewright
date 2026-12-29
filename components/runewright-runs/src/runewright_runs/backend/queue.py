"""What a worker does with the table of the runs.

Each method checks that the worker still has the run, and raises ``RunLostError`` if
another one took it over. So nothing is counted twice.
"""

from collections.abc import AsyncGenerator, Callable, Mapping, Sequence
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Final

from appkit_commons.database.session import get_asyncdb_session
from runewright.evidence import Evidence
from runewright.proposing import Proposal
from runewright.testing import Reading
from runewright_projects import ProjectEntity, Sessions
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_runs.backend.entities import RunEntity, RunReadingEntity
from runewright_runs.backend.models import (
    End,
    Glimpse,
    Job,
    Order,
    RunKind,
    RunLostError,
    Source,
    Sources,
    Step,
)
from runewright_runs.backend.repository import reading_repo, run_repo
from runewright_runs.backend.results import measure_run

GIVEN_UP_AFTER: Final = timedelta(seconds=30)
"""A worker that has not reported for so long has stopped."""

_LONGEST_PROBLEM: Final = 300


def _with_words(note: str, words: Mapping[str, str]) -> str:
    """Name a question by its words, because nobody knows its number."""
    name, colon, rest = note.partition(":")
    return f"{words.get(name, name)}{colon}{rest}"


class RunQueue:
    """The table of the runs, as the workers use it."""

    def __init__(
        self,
        session: Sessions = get_asyncdb_session,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """Connect the table."""
        self._session = session
        self._clock = clock

    async def take(self, worker: str) -> Job | None:
        """Give a waiting run to a worker, or one whose worker has stopped."""
        now = self._clock()
        before = now - GIVEN_UP_AFTER
        async with self._session() as session:
            run_id = await run_repo.find_next(session, before)
            if run_id is None or not await run_repo.claim(
                session, run_id, worker, now=now, given_up_before=before
            ):
                return None
            run = await session.get_one(RunEntity, run_id, populate_existing=True)
            project = await session.get_one(ProjectEntity, run.project_id)
            asked = [line.strip() for line in run.goal.splitlines()]
            return Job(
                id=run.id,
                project_id=project.id,
                project=project.slug,
                kind=RunKind(run.kind),
                profile=project.profile,
                model=run.model,
                languages=project.languages,
                questions=[*project.questions, *filter(None, asked)],
                documents=run.documents,
                passes=run.passes,
                ontology=run.ontology,
                subjects=run.subjects,
                spent=run.spent,
                cost_limit=run.cost_limit,
                seconds=run.seconds,
            )

    async def has_project(self, project_id: int) -> bool:
        """Return whether a project still exists."""
        async with self._session() as session:
            return await session.get(ProjectEntity, project_id) is not None

    async def load(
        self, job: Job, sources: Sources
    ) -> tuple[dict[str, Source], Sequence[Evidence]]:
        """Return the documents of a run by their names, and their records."""
        async with self._session() as session:
            found = await sources.find(session, job.project_id)
            chosen = {each.name: each for each in found if each.id in job.documents}
            return chosen, await sources.evidence(
                session, job.project_id, job.documents
            )

    async def report(
        self, run_id: int, worker: str, *, spent: float, seconds: float
    ) -> Order:
        """Say that the worker is still there. Return what a person wants."""
        async with self._hold(run_id, worker) as (_, run):
            run.spent, run.seconds = spent, seconds
            return Order(wish=run.wish, cost_limit=run.cost_limit)

    async def begin_reading(self, run_id: int, worker: str, total: int) -> set[str]:
        """Return the records that the run has read already."""
        async with self._hold(run_id, worker) as (session, run):
            run.total = total
            rows = await reading_repo.find_by_run(session, run.id)
            return {row.record for row in rows}

    async def add_reading(
        self,
        run_id: int,
        worker: str,
        reading: Reading | None,
        *,
        glimpse: Glimpse,
        record: str,
        spent: float,
    ) -> None:
        """Store what was found in a passage, together with its cost."""
        async with self._hold(run_id, worker) as (session, run):
            run.done += 1
            run.spent = spent
            if glimpse.document_id not in run.documents:
                return  # It was deleted in the meantime.
            session.add(
                RunReadingEntity(
                    run_id=run.id,
                    document_id=glimpse.document_id,
                    record=record,
                    reading=reading.model_dump(mode="json") if reading else None,
                )
            )
            run.glimpse = glimpse.model_dump()
            if reading:
                run.things += len(reading.things)
                run.relations += len(reading.relations)
            else:
                run.failed += 1

    async def follow_draft(
        self,
        run_id: int,
        worker: str,
        step: Step,
        glimpse: Glimpse | None,
        *,
        spent: float,
    ) -> None:
        """Note how far a draft is."""
        async with self._hold(run_id, worker) as (_, run):
            for name, value in step:
                setattr(run, name, value)
            run.spent = spent
            if glimpse:
                run.glimpse = glimpse.model_dump()

    async def add_draft(self, run_id: int, worker: str, proposal: Proposal) -> None:
        """Store the new version of the ontology."""
        async with self._hold(run_id, worker) as (session, run):
            # Not their count: a deleted run must not give its number to a new one.
            versions = await run_repo.find_versions(session, run.project_id)
            number = max((int(each.split(".")[1]) for each in versions), default=0)
            run.version = f"0.{number + 1}.0"
            ontology = proposal.ontology.model_copy(update={"version": run.version})
            run.ontology = ontology.model_dump(mode="json", by_alias=True)
            run.subjects = {
                name: subject.model_dump(exclude={"confirmed"})
                for name, subject in proposal.subjects.items()
            }
            words = {each.id: f"“{each.text}”" for each in ontology.questions}
            run.notes = [_with_words(note, words) for note in proposal.notes]

    async def close(
        self,
        run_id: int,
        worker: str,
        end: End,
        problem: str,
        *,
        spent: float,
        seconds: float,
    ) -> None:
        """Give the run back, because it is done or has to stop."""
        async with self._hold(run_id, worker) as (session, run):
            run.status, run.reason = end.status, end.reason or ""
            run.problem = problem[:_LONGEST_PROBLEM]
            run.worker = run.wish = ""
            run.spent, run.seconds = spent, seconds
            if end.is_final:
                await measure_run(session, run)
                run.ended_at = self._clock()

    @asynccontextmanager
    async def _hold(
        self, run_id: int, worker: str
    ) -> AsyncGenerator[tuple[AsyncSession, RunEntity]]:
        async with self._session() as session:
            run = await run_repo.find_held(session, run_id, worker)
            if run is None:
                raise RunLostError
            run.seen_at = self._clock()
            yield session, run
