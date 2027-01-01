"""What a person can do with the runs of a project."""

import math
from collections.abc import Awaitable, Callable, Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Final

from appkit_commons.database.session import get_asyncdb_session
from runewright.ontology import Ontology
from runewright_models import LanguageModel, ModelService, model_label
from runewright_projects import Role, Sessions, require_role
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_runs.backend.entities import RunEntity
from runewright_runs.backend.models import (
    NewRun,
    Options,
    Refusal,
    Run,
    RunKind,
    RunNotFoundError,
    RunRefusedError,
    RunStatus,
    Snapshot,
    Sources,
    StopReason,
    Wish,
)
from runewright_runs.backend.repository import reading_repo, run_repo
from runewright_runs.backend.results import measure_run

_LEFT_ALONE_AFTER: Final = timedelta(seconds=20)
"""A run that waits longer than this has no worker."""

_SHOWN: Final = 50
"""The number of earlier runs in the list."""

type Names = Callable[[Iterable[int]], Awaitable[Mapping[int, str]]]


class RunService:
    """Starts, stops and shows runs.

    Each method gets the signed-in person and the address of the project first, and
    checks the role itself. It raises ``ProjectNotFoundError`` if the role is missing,
    ``RunNotFoundError`` if the run belongs to another project, and ``RunRefusedError``
    if the change does not fit the state of the run.
    """

    def __init__(
        self,
        sources: Sources,
        *,
        names: Names,
        models: ModelService,
        cost_limit: float,
        session: Sessions = get_asyncdb_session,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """Connect the service.

        Args:
            sources: The documents of the projects.
            names: Returns the names of people for their ids.
            models: The models that an administrator has set up.
            cost_limit: The limit of a new run in dollars.
            session: Opens a session of the database.
            clock: Returns the time.
        """
        self._sources = sources
        self._names = names
        self._models = models
        self._cost_limit = cost_limit
        self._session = session
        self._clock = clock

    # ── Look ────────────────────────────────────────────────────────────

    async def look(
        self, user_id: int, slug: str, run_id: int | None = None
    ) -> Snapshot:
        """Return a run, or the last one, and the last results of the project."""
        async with self._session() as session:
            project, member = await require_role(session, user_id, slug)
            newest = await run_repo.find_by_project(session, project.id, 1)
            last = newest[0] if newest else None
            run = await _find(session, project.id, run_id) if run_id else last
            drafted = await run_repo.find_last_drafted(session, project.id)
            measured = await run_repo.find_last_measured(session, project.id)
            sources = list(await self._sources.find(session, project.id))
        rows = {"last": last, "run": run, "drafted": drafted, "measured": measured}
        found = {row.id: row for row in rows.values() if row}
        shown = {each.id: each for each in await self._show(found.values())}
        return Snapshot(
            **{name: shown[row.id] for name, row in rows.items() if row},
            sources=sources,
            can_edit=Role(member.role).covers(Role.EDITOR),
        )

    async def earlier(self, user_id: int, slug: str) -> list[Run]:
        """Return the runs of a project, the last one first."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug)
            rows = await run_repo.find_by_project(session, project.id, _SHOWN)
        return await self._show(rows)

    async def options(self, user_id: int, slug: str) -> Options:
        """Return what a person can choose for a new run. Only for editors."""
        models = await self._offered(user_id, slug)
        keys = [each.key for each in models]
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.EDITOR)
            drafted = await run_repo.find_last_drafted(session, project.id)
            last = await run_repo.find_by_project(session, project.id, 1)
            used = [run.model for run in last if run.model in keys]
            return Options(
                sources=list(await self._sources.find(session, project.id)),
                characters=dict(
                    await self._sources.count_characters(session, project.id)
                ),
                questions=project.questions,
                models=models,
                model=next(iter([*used, *keys]), ""),
                version=drafted.version if drafted else "",
                ontology=drafted.ontology if drafted else None,
                is_busy=await run_repo.find_active(session, project.id) is not None,
                cost_limit=self._cost_limit,
            )

    async def ontology(self, user_id: int, slug: str, run_id: int) -> Ontology:
        """Return the version that a run has drafted or read with."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug)
            run = await _find(session, project.id, run_id)
            if not run.ontology:
                raise RunNotFoundError
            return Ontology.model_validate(run.ontology)

    # ── Change ──────────────────────────────────────────────────────────

    async def start(self, user_id: int, slug: str, new: NewRun) -> int:
        """Write a run into the table for the workers. Only for editors."""
        models = await self._offered(user_id, slug)
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.EDITOR)
            if await run_repo.find_active(session, project.id):
                raise RunRefusedError(Refusal.ALREADY_RUNS)
            if not models:
                raise RunRefusedError(Refusal.NO_MODEL)
            if new.model not in {each.key for each in models}:
                raise RunRefusedError(Refusal.MODEL_GONE)
            documents = [
                each.id
                for each in await self._sources.find(session, project.id)
                if each.id in new.documents and each.count(new.kind)
            ]
            if not documents:
                raise RunRefusedError(Refusal.NO_DOCUMENTS)
            run = RunEntity(
                project_id=project.id,
                kind=new.kind,
                started_by=user_id,
                documents=documents,
                passes=new.passes,
                goal=new.goal,
                model=new.model,
                cost_limit=self._cost_limit,
            )
            if new.kind == RunKind.READ:
                drafted = await run_repo.find_last_drafted(session, project.id)
                if drafted is None:
                    raise RunRefusedError(Refusal.NO_VERSION)
                run.version, run.ontology = drafted.version, drafted.ontology
                run.subjects = drafted.subjects
            try:
                await run_repo.create(session, run)
            except IntegrityError:
                raise RunRefusedError(Refusal.ALREADY_RUNS) from None
            return run.id

    async def pause(self, user_id: int, slug: str, run_id: int) -> None:
        """Let a run stop after the passages that are open now. Only for editors."""
        async with self._session() as session:
            run = await _change(session, user_id, slug, run_id)
            if run.status == RunStatus.RUNNING:
                run.wish = Wish.PAUSE
            elif run.status == RunStatus.WAITING:
                run.status = RunStatus.PAUSED
            else:
                raise RunRefusedError(Refusal.TOO_LATE)
            run.halted_by = user_id

    async def resume(self, user_id: int, slug: str, run_id: int) -> None:
        """Let a paused or stopped run go on. Only for editors."""
        async with self._session() as session:
            run = await _change(session, user_id, slug, run_id)
            if run.status not in {RunStatus.PAUSED, RunStatus.STOPPED}:
                raise RunRefusedError(Refusal.TOO_LATE)
            if run.spent >= run.cost_limit:
                raise RunRefusedError(Refusal.LIMIT_TOO_LOW)
            self._let_wait(run)

    async def end(self, user_id: int, slug: str, run_id: int) -> None:
        """Stop a run for good and keep what it has found. Only for editors.

        A worker ends its run after the open passages. The run ends at once if it has
        no worker any more, or if it waits for these passages already.
        """
        async with self._session() as session:
            run = await _change(session, user_id, slug, run_id)
            run.halted_by = user_id
            is_held = run.status == RunStatus.RUNNING
            if is_held and not (run.wish or self._is_left_alone(run)):
                run.wish = Wish.END
                return
            run.status, run.ended_at = RunStatus.ENDED, self._clock()
            run.worker = run.wish = ""
            await measure_run(session, run)

    async def delete(self, user_id: int, slug: str, run_id: int) -> None:
        """Delete a run that has ended, with all that it found. Only for editors."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.EDITOR)
            run = await _find(session, project.id, run_id, lock=True)
            if run.ended_at is None:
                raise RunRefusedError(Refusal.TOO_LATE)
            await run_repo.delete_by_id(session, run.id)

    async def set_limit(
        self, user_id: int, slug: str, run_id: int, cost_limit: float
    ) -> None:
        """Set another cost limit. Only for editors.

        A run that stopped at its limit goes on with a higher one.
        """
        async with self._session() as session:
            run = await _change(session, user_id, slug, run_id)
            if not math.isfinite(cost_limit) or cost_limit <= run.spent:
                raise RunRefusedError(Refusal.LIMIT_TOO_LOW)
            run.cost_limit = cost_limit
            if run.status == RunStatus.STOPPED and run.reason == StopReason.LIMIT:
                self._let_wait(run)

    async def forget_document(self, session: AsyncSession, document_id: int) -> None:
        """Delete what the runs have found in a document that is deleted."""
        # This waits for the workers. After it, none of them stores a reading any more.
        await run_repo.forget_document(session, document_id)
        await reading_repo.delete_by_document(session, document_id)

    async def _offered(self, user_id: int, slug: str) -> list[LanguageModel]:
        """Return the models that the project can use. Only for editors."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.EDITOR)
        return await self._models.offered(project.profile)

    def _let_wait(self, run: RunEntity) -> None:
        run.status, run.halted_by = RunStatus.WAITING, None
        run.reason, run.problem, run.seen_at = "", "", self._clock()

    def _is_left_alone(self, run: RunEntity) -> bool:
        """Whether no worker has taken or reported a run for a while."""
        since = _with_zone(run.seen_at or run.created)
        is_working = run.status in {RunStatus.WAITING, RunStatus.RUNNING}
        return is_working and self._clock() - since > _LEFT_ALONE_AFTER

    async def _show(self, rows: Iterable[RunEntity]) -> list[Run]:
        rows = list(rows)
        names = await self._names(
            {id_ for row in rows for id_ in (row.started_by, row.halted_by) if id_}
        )
        titles = await self._models.titles() if rows else {}

        def shown(row: RunEntity) -> Run:
            values = row.to_dict() | {
                "created": _with_zone(row.created),
                "ended_at": _with_zone(row.ended_at) if row.ended_at else None,
                "started_by": names.get(row.started_by, ""),
                "halted_by": names.get(row.halted_by or 0, ""),
                "is_left_alone": self._is_left_alone(row),
                "model": titles.get(row.model) or model_label(row.model),
            }
            return Run.model_validate(values)

        return [shown(row) for row in rows]


def _with_zone(time: datetime) -> datetime:
    """SQLite gives back a time without its zone, which is UTC."""
    return time.replace(tzinfo=time.tzinfo or UTC)


async def _find(
    session: AsyncSession, project_id: int, run_id: int, *, lock: bool = False
) -> RunEntity:
    run = await run_repo.find_in_project(session, project_id, run_id, lock=lock)
    if run is None:
        raise RunNotFoundError
    return run


async def _change(
    session: AsyncSession, user_id: int, slug: str, run_id: int
) -> RunEntity:
    """Return a run that an editor wants to change and that has not ended."""
    project, _ = await require_role(session, user_id, slug, Role.EDITOR)
    run = await _find(session, project.id, run_id, lock=True)
    if run.ended_at:
        raise RunRefusedError(Refusal.TOO_LATE)
    return run
