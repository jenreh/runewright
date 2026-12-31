"""What the two kinds of runs do. The core does the work, and the table keeps it."""

import asyncio
from collections.abc import Callable, Sequence
from decimal import Decimal
from typing import Final, Protocol, override

from runewright.evidence import Evidence
from runewright.models import ModelError
from runewright.ontology import Ontology, Question
from runewright.proposing import KnownSubject, Progress, propose
from runewright.testing import PassageReader, Subject

from runewright_runs.backend import glimpse
from runewright_runs.backend.control import Control, Gate, HaltedError, Model
from runewright_runs.backend.models import Job, RunKind, Source, Sources, Step
from runewright_runs.backend.queue import RunQueue


class Connection(Protocol):
    """The models of the runs."""

    async def connect(self, job: Job, on_cost: Callable[[Decimal], None]) -> Model: ...

    def delete_project(self, project_id: int) -> None: ...


_READ: Final = "prose"
"""Tables are loaded by their columns later, so no model reads their rows."""


class Jobs:
    """Carries out the runs."""

    def __init__(
        self, queue: RunQueue, sources: Sources, models: Connection, *, at_once: int = 4
    ) -> None:
        """Connect the jobs. They read so many passages *at once*."""
        self._queue = queue
        self._sources = sources
        self._models = models
        self._at_once = at_once

    async def carry_out(self, job: Job, worker: str, control: Control) -> None:
        """Do the work of a run. Raise ``HaltedError`` if it has to stop before."""
        try:
            model = await self._models.connect(job, control.pay)
        except ModelError as error:
            control.fail(str(error))
            raise HaltedError from error
        sources, records = await self._queue.load(job, self._sources)
        work = _WORK[job.kind](self._queue, job, worker, control)
        await work.do(model, sources, records, self._at_once)

    async def clean_up(self, job: Job) -> None:
        """Delete the last answers if the project was deleted in the meantime."""
        if not await self._queue.has_project(job.project_id):
            self._models.delete_project(job.project_id)


class _Work:
    """What both kinds of runs need."""

    def __init__(
        self, queue: RunQueue, job: Job, worker: str, control: Control
    ) -> None:
        self._queue = queue
        self._job = job
        self._worker = worker
        self._control = control
        self._writes = asyncio.Lock()

    async def do(
        self,
        model: Model,
        sources: dict[str, Source],
        records: Sequence[Evidence],
        at_once: int,
    ) -> None:
        """Do all of the work, or raise ``HaltedError``."""
        raise NotImplementedError


class _Reading(_Work):
    """Reads each passage with the ontology and stores what it finds."""

    @override
    async def do(
        self,
        model: Model,
        sources: dict[str, Source],
        records: Sequence[Evidence],
        at_once: int,
    ) -> None:
        ontology = Ontology.model_validate(self._job.ontology)
        reader = PassageReader(ontology, model, readings=self._job.passes)
        passages = [record for record in records if record.kind == _READ]
        done = await self._queue.begin_reading(
            self._job.id, self._worker, len(passages)
        )
        open_ = iter([record for record in passages if record.id not in done])

        async def read_on() -> None:
            # All of them take from the same list.
            while not self._control.halt and (record := next(open_, None)):
                await self._read(reader, ontology, sources[record.document_id], record)

        async with asyncio.TaskGroup() as group:
            for _ in range(at_once):
                group.create_task(read_on())
        # With the last passage the run is done, whatever a person wanted.
        if self._control.problem or next(open_, None):
            raise HaltedError

    async def _read(
        self,
        reader: PassageReader,
        ontology: Ontology,
        source: Source,
        record: Evidence,
    ) -> None:
        try:
            reading, _ = await reader.read(record, self._subject(source))
        except ModelError as error:
            self._control.fail(str(error))
            return
        async with self._writes:
            await self._queue.add_reading(
                self._job.id,
                self._worker,
                reading,
                glimpse=glimpse.of_reading(source, record, reading, ontology),
                record=record.id,
                spent=self._control.spent,
            )

    def _subject(self, source: Source) -> Subject:
        """Return what a document describes. The word of a person counts first."""
        own = Subject(name=source.subject or source.name)
        if (drafted := self._job.subjects.get(str(source.id))) is None:
            return own
        known = Subject.model_validate(drafted)
        if source.is_subject_confirmed and known.name != own.name:
            # The other names belong to what the draft has found.
            return own.model_copy(update={"many": known.many})
        return known


class _Drafting(_Work):
    """Looks for types in the documents and drafts a new version from them."""

    _step = Step()

    @override
    async def do(
        self,
        model: Model,
        sources: dict[str, Source],
        records: Sequence[Evidence],
        at_once: int,
    ) -> None:
        by_id = {record.id: record for record in records}

        async def follow(step: Progress) -> None:
            record = by_id.get(step.record)
            await self._follow(step, sources, record)

        proposal = await propose(
            self._job.project,
            self._job.languages,
            [
                Question(id=f"q{number}", text=question, priority="must")
                for number, question in enumerate(self._job.questions, start=1)
            ],
            list(records),
            Gate(model, self._control),
            subjects={
                source.name: KnownSubject(name=source.subject, confirmed=True)
                for source in sources.values()
                if source.is_subject_confirmed
            },
            workers=at_once,
            on_progress=follow,
        )
        await self._queue.add_draft(self._job.id, self._worker, proposal, sources)

    async def _follow(
        self, step: Progress, sources: dict[str, Source], record: Evidence | None
    ) -> None:
        async with self._writes:
            last = self._step
            is_drafting = step.stage == "draft"
            self._step = Step(
                is_drafting=is_drafting,
                # The step to the draft has no numbers of its own.
                done=last.done if is_drafting else step.done,
                total=last.total if is_drafting else step.total,
                things=last.things + len(step.things),
                relations=last.relations + len(step.relations),
            )
            seen = (
                glimpse.of_progress(sources[record.document_id], record, step)
                if record
                else None
            )
            await self._queue.follow_draft(
                self._job.id,
                self._worker,
                self._step,
                seen,
                spent=self._control.spent,
            )


_WORK: Final[dict[RunKind, type[_Work]]] = {
    RunKind.READ: _Reading,
    RunKind.TYPES: _Drafting,
}
