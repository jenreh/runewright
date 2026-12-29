"""Queries for runs and their readings."""

from collections.abc import Sequence
from datetime import datetime

from appkit_commons.database.base_repository import BaseRepository
from sqlalchemy import Select, and_, delete, func, null, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_runs.backend.entities import RunEntity, RunReadingEntity
from runewright_runs.backend.models import RunKind, RunStatus


def _of_project(project_id: int) -> Select[RunEntity]:
    """The runs of a project, the last one first."""
    return (
        select(RunEntity)
        .where(RunEntity.project_id == project_id)
        .order_by(RunEntity.id.desc())
    )


class RunRepository(BaseRepository[RunEntity, AsyncSession]):
    """The runs of all projects."""

    @property
    def model_class(self) -> type[RunEntity]:
        return RunEntity

    # ── For people ──────────────────────────────────────────────────────

    async def find_active(
        self, session: AsyncSession, project_id: int
    ) -> RunEntity | None:
        """Return the run that can still go on."""
        return await session.scalar(
            _of_project(project_id).where(RunEntity.ended_at.is_(None))
        )

    async def find_by_project(
        self, session: AsyncSession, project_id: int, limit: int
    ) -> Sequence[RunEntity]:
        """Return the last runs."""
        return (await session.scalars(_of_project(project_id).limit(limit))).all()

    async def find_in_project(
        self, session: AsyncSession, project_id: int, run_id: int, *, lock: bool = False
    ) -> RunEntity | None:
        """Return a run only if it belongs to this project."""
        query = _of_project(project_id).where(RunEntity.id == run_id)
        return await session.scalar(query.with_for_update() if lock else query)

    async def find_last_drafted(
        self, session: AsyncSession, project_id: int
    ) -> RunEntity | None:
        """Return the run that drafted the last version."""
        return await session.scalar(
            _of_project(project_id)
            .where(
                RunEntity.kind == RunKind.TYPES,
                RunEntity.status == RunStatus.FINISHED,
            )
            .limit(1)
        )

    async def find_last_measured(
        self, session: AsyncSession, project_id: int
    ) -> RunEntity | None:
        """Return the last run that read all its documents."""
        return await session.scalar(
            _of_project(project_id)
            .where(
                RunEntity.kind == RunKind.READ,
                RunEntity.status == RunStatus.FINISHED,
            )
            .limit(1)
        )

    async def count_drafts(self, session: AsyncSession, project_id: int) -> int:
        """Return how many versions were drafted."""
        query = select(func.count()).where(
            RunEntity.project_id == project_id,
            RunEntity.kind == RunKind.TYPES,
            RunEntity.status == RunStatus.FINISHED,
        )
        return await session.scalar(query) or 0

    # ── For workers ─────────────────────────────────────────────────────

    async def find_next(
        self, session: AsyncSession, given_up_before: datetime
    ) -> int | None:
        """Return the id of a run that no worker has.

        A worker that reported last before *given_up_before* has stopped.
        """
        query = (
            select(RunEntity.id)
            .where(_is_free(given_up_before))
            .order_by(RunEntity.id)
            .limit(1)
        )
        return await session.scalar(query)

    async def claim(
        self,
        session: AsyncSession,
        run_id: int,
        worker: str,
        *,
        now: datetime,
        given_up_before: datetime,
    ) -> bool:
        """Give a run to a worker, unless another one was faster."""
        claimed = await session.scalars(
            update(RunEntity)
            # The database checks this again after it has waited for the other worker.
            .where(RunEntity.id == run_id, _is_free(given_up_before))
            .values(status=RunStatus.RUNNING, worker=worker, seen_at=now)
            .returning(RunEntity.id)
        )
        return claimed.first() is not None

    async def find_held(
        self, session: AsyncSession, run_id: int, worker: str
    ) -> RunEntity | None:
        """Return a run only if this worker still has it."""
        return await session.scalar(
            select(RunEntity)
            .where(
                RunEntity.id == run_id,
                RunEntity.worker == worker,
                RunEntity.status == RunStatus.RUNNING,
            )
            .with_for_update()
        )

    async def forget_document(self, session: AsyncSession, document_id: int) -> None:
        """Remove a document from the active runs and the sentences that came from it."""
        active = await session.scalars(
            select(RunEntity).where(RunEntity.ended_at.is_(None)).with_for_update()
        )
        for run in active:
            run.documents = [id_ for id_ in run.documents if id_ != document_id]
        await session.flush()
        await session.execute(
            update(RunEntity)
            .where(RunEntity.glimpse["document_id"].as_integer() == document_id)
            .values(glimpse=null())
        )


def _is_free(given_up_before: datetime):  # noqa: ANN202 - a part of a query
    return or_(
        RunEntity.status == RunStatus.WAITING,
        and_(
            RunEntity.status == RunStatus.RUNNING, RunEntity.seen_at < given_up_before
        ),
    )


class RunReadingRepository(BaseRepository[RunReadingEntity, AsyncSession]):
    """What the runs found in the passages."""

    @property
    def model_class(self) -> type[RunReadingEntity]:
        return RunReadingEntity

    async def find_by_run(
        self, session: AsyncSession, run_id: int
    ) -> Sequence[RunReadingEntity]:
        """Return the readings in the order in which they were written."""
        query = (
            select(RunReadingEntity)
            .where(RunReadingEntity.run_id == run_id)
            .order_by(RunReadingEntity.id)
        )
        return (await session.scalars(query)).all()

    async def delete_by_document(self, session: AsyncSession, document_id: int) -> None:
        """Delete everything that was found in a document."""
        await session.execute(
            delete(RunReadingEntity).where(RunReadingEntity.document_id == document_id)
        )


run_repo = RunRepository()
reading_repo = RunReadingRepository()
