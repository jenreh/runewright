"""Runs, what they need and what they found."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from enum import StrEnum
from typing import Any, Final, Protocol

from pydantic import Field
from runewright.base import DomainModel
from runewright.evidence import Evidence
from runewright.testing import Measure
from runewright_models import LanguageModel
from sqlalchemy.ext.asyncio import AsyncSession

LONGEST_GOAL: Final = 2000


class RunKind(StrEnum):
    """What a run does."""

    TYPES = "types"
    """It looks for the types and relations of a new version of the ontology."""

    READ = "read"
    """It reads the documents with the last version and measures the result."""


class RunStatus(StrEnum):
    """Where a run is. The last two are its end."""

    WAITING = "waiting"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    FINISHED = "finished"
    ENDED = "ended"
    """A person ended it early and kept what it had found."""


class StopReason(StrEnum):
    """Why a run stopped without being asked."""

    LIMIT = "limit"
    MODEL = "model"
    """The model refuses or does not answer."""

    NOTHING = "nothing"
    """There is nothing to draft types from."""

    ERROR = "error"


class Wish(StrEnum):
    """What a person wants from a run that a worker has."""

    PAUSE = "pause"
    END = "end"


class Refusal(StrEnum):
    """Why an editor cannot do something with a run."""

    ALREADY_RUNS = "already_runs"
    NO_DOCUMENTS = "no_documents"
    NO_VERSION = "no_version"
    NO_MODEL = "no_model"
    MODEL_GONE = "model_gone"
    LIMIT_TOO_LOW = "limit_too_low"
    TOO_LATE = "too_late"


class RunNotFoundError(Exception):
    """The project has no such run."""


class RunRefusedError(Exception):
    """The person has the right to do this, but it does not work now."""

    def __init__(self, reason: Refusal) -> None:
        super().__init__(reason)
        self.reason = reason


class RunLostError(Exception):
    """Another worker has the run now, or it is gone."""


class NewRun(DomainModel):
    """What a person chooses in the dialog "New analysis"."""

    kind: RunKind
    documents: list[int] = Field(min_length=1)
    model: str
    """The key of a ``LanguageModel``."""

    passes: int = Field(default=1, ge=1, le=2)
    goal: str = Field(default="", max_length=LONGEST_GOAL)
    """What the ontology has to answer besides the project questions, one per line."""


class Source(DomainModel):
    """A document of the project, as far as a run needs it."""

    id: int
    name: str
    subject: str = ""
    is_subject_confirmed: bool = False
    language: str = ""
    """Empty if the document has several languages."""

    is_open: bool = False
    """Whether it still has to be read into passages."""

    pages: int = 0
    passages: int = 0
    tables: int = 0
    figures: int = 0

    def count(self, kind: RunKind) -> int:
        """Return how many passages a run reads. Only a draft looks at tables."""
        return self.passages + (self.tables if kind == RunKind.TYPES else 0)


class Sources(Protocol):
    """The documents of the projects. Another package has them."""

    async def find(self, session: AsyncSession, project_id: int) -> Sequence[Source]:
        """Return all documents of a project."""
        ...

    async def count_characters(
        self, session: AsyncSession, project_id: int
    ) -> Mapping[int, int]:
        """Return the length of all passages for each document."""
        ...

    async def evidence(
        self, session: AsyncSession, project_id: int, documents: Sequence[int]
    ) -> Sequence[Evidence]:
        """Return the records. The name of the source is their ``document_id``."""
        ...


class Word(DomainModel):
    """A part of a sentence. A part with a type is a thing."""

    text: str
    type: str = ""


class Glimpse(DomainModel):
    """The passage that was read last, for the people who watch."""

    document: str
    document_id: int
    page: int | None = None
    language: str = ""
    words: list[Word] = []
    relation: str = ""
    refused: str = ""
    """Why the relation was left out, or nothing."""


class Run(DomainModel):
    """A run, as the members of its project see it."""

    id: int
    kind: RunKind
    status: RunStatus
    wish: str = ""
    reason: str = ""
    problem: str = ""
    """What the model service said."""

    started_by: str = ""
    halted_by: str = ""
    """The person who paused or ended it."""

    created: datetime
    ended_at: datetime | None = None
    model: str
    """What the model is called."""

    version: str = ""
    goal: str = ""
    passes: int = 1
    documents: list[int] = []
    is_drafting: bool = False
    done: int = 0
    total: int = 0
    failed: int = 0
    things: int = 0
    relations: int = 0
    spent: float = 0
    cost_limit: float
    seconds: float = 0
    """How long it has worked, without the time in which it was paused."""

    glimpse: Glimpse | None = None
    measures: list[Measure] = []
    notes: list[str] = []
    types_drafted: int = 0
    relations_drafted: int = 0
    is_left_alone: bool = False
    """No worker has taken it for a while."""

    @property
    def is_active(self) -> bool:
        """Whether it can go on."""
        return self.ended_at is None

    @property
    def is_working(self) -> bool:
        """Whether it changes without a person."""
        return self.status in {RunStatus.WAITING, RunStatus.RUNNING}


class Job(DomainModel):
    """What a worker needs to carry out a run."""

    id: int
    project_id: int
    project: str
    kind: RunKind
    profile: str
    model: str
    languages: list[str]
    questions: list[str]
    documents: list[int]
    passes: int
    ontology: dict[str, Any] | None
    subjects: dict[str, Any]
    spent: float
    cost_limit: float
    seconds: float


class Snapshot(DomainModel):
    """A run, and what the other parts of the page need."""

    last: Run | None = None
    run: Run | None = None
    """The one that was asked for, or the last one."""

    drafted: Run | None = None
    """The run that drafted the last version."""

    measured: Run | None = None
    """The last run that read all its documents."""

    sources: list[Source] = []
    can_edit: bool = False


class Options(DomainModel):
    """What a person can choose for a new run."""

    sources: list[Source]
    characters: dict[int, int]
    """The length of all passages for each document."""

    questions: list[str]
    models: list[LanguageModel]
    """The ones that the project can use."""

    model: str = ""
    """The one that the last run had, or the first one."""

    version: str = ""
    """The version with which documents can be read, or nothing."""

    ontology: dict[str, Any] | None = None
    is_busy: bool = False
    """Whether another run is still active."""

    cost_limit: float

    def find_model(self, key: str) -> LanguageModel | None:
        """Return the model with this key, if the project can use it."""
        return next((each for each in self.models if each.key == key), None)


class Step(DomainModel):
    """How far a draft is."""

    is_drafting: bool = False
    """Whether all passages are read and the types are drafted now."""

    done: int = 0
    total: int = 0
    things: int = 0
    relations: int = 0


class End(DomainModel):
    """What becomes of a run when its worker gives it back."""

    status: RunStatus = RunStatus.FINISHED
    reason: StopReason | None = None

    @property
    def is_final(self) -> bool:
        """Whether the run cannot go on."""
        is_done = self.status in {RunStatus.FINISHED, RunStatus.ENDED}
        return is_done or self.reason == StopReason.NOTHING


class Order(DomainModel):
    """What a worker is told when it reports."""

    wish: str = ""
    cost_limit: float
