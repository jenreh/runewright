"""What the model answers while it proposes, and what comes out."""

from collections.abc import Awaitable, Callable
from typing import Literal

from pydantic import Field

from runewright.base import DomainModel
from runewright.ontology import AttributeType, Ontology


class ProposalError(Exception):
    """No draft can be proposed."""


# ── Answers of the model ───────────────────────────────────────────────────


class SubjectAnswer(DomainModel):
    name: str
    aliases: list[str]
    many: bool  # the document describes many things


class Thing(DomainModel):
    name: str
    kind: str
    quote: str


class Link(DomainModel):
    source: str
    relation: str
    target: str
    quote: str


class PassageAnswer(DomainModel):
    things: list[Thing]
    relations: list[Link]


type Layout = Literal[
    "rows_are_things", "name_value_sheet", "columns_are_things", "other"
]
type Role = Literal[
    "identifier",
    "name",
    "measured_value",
    "category",
    "reference",
    "row_number",
    "note",
]


class Column(DomainModel):
    """A column, or a property if the table lists them in its rows."""

    label: str
    name: str
    role: Role
    unit: str
    target_kind: str


class TableAnswer(DomainModel):
    layout: Layout
    kind: str
    columns: list[Column]


# A list, because a hosted model can return a field with free keys only empty.
class Label(DomainModel):
    language: str
    text: str


class PlannedType(DomainModel):
    name: str
    labels: list[Label]
    definition: str
    confused_with: str
    example: str
    questions: list[str]
    holds_values: bool = False  # the one type for all properties and measured values


class Plan(DomainModel):
    types: list[PlannedType]


class Assigned(DomainModel):
    kind: str
    type: str


class Assignment(DomainModel):
    answers: list[Assigned]


class Identity(DomainModel):
    answer: Literal["same_thing", "each_has_its_own"]


class Scope(DomainModel):
    answer: Literal["one", "several_alike", "several_different"]


class AttributePlan(DomainModel):
    name: str
    type: AttributeType
    unit: str


class Details(DomainModel):
    key: str
    attributes: list[AttributePlan]
    is_work: bool = False  # work that people do, which a text often names by a verb


class Pair(DomainModel):
    source: str
    target: str


class RelationPlan(DomainModel):
    name: str
    labels: list[Label]
    definition: str
    pairs: list[Pair]


class PathPlan(DomainModel):
    question: str
    path: list[str]


class RelationsAnswer(DomainModel):
    main: str
    relations: list[RelationPlan]
    paths: list[PathPlan]


# ── Candidates ─────────────────────────────────────────────────────────────

type Named = tuple[str, str, str]  # kind, name and document


class Kind(DomainModel):
    """A short term for what things are, with its support."""

    documents: set[str]
    mentions: int
    examples: list[str]


class FieldFound(DomainModel):
    kind: str
    name: str
    type: AttributeType
    unit: str
    record: str  # the table that holds the column
    only_words: bool = False  # it has values, and none is a number


class TableCandidates(DomainModel):
    things: list[Named] = Field(default_factory=list)
    attributes: list[FieldFound] = Field(default_factory=list)
    links: list[tuple[str, str, str, str]] = Field(default_factory=list)


class Score(DomainModel):
    coverage: float  # things that fit a type
    agreement: float  # the same name lands in the same type
    must: float  # "must" questions that the types cover
    leftovers: list[str]
    confused: dict[str, list[str]]
    overlapping: dict[tuple[str, str], list[str]]  # types that share their names
    overlap: float  # the largest share of names that such a pair has in common

    @property
    def value(self) -> float:
        return self.coverage * self.agreement * self.must * (1 - self.overlap)


# ── Progress ───────────────────────────────────────────────────────────────


class Progress(DomainModel):
    """How far a proposal is, for somebody who follows it."""

    stage: Literal["passages", "draft"]
    """First the passages are read, then the types are drafted from them."""

    done: int = 0
    total: int = 0
    record: str = ""
    """The passage that was just read, with what was found in it."""

    things: list[Thing] = Field(default_factory=list)
    relations: list[Link] = Field(default_factory=list)


type Follow = Callable[[Progress], Awaitable[None]]


# ── Results ────────────────────────────────────────────────────────────────


class KnownSubject(DomainModel):
    """The thing that a document describes. A person can confirm it."""

    name: str
    aliases: list[str] = Field(default_factory=list)
    many: bool = False
    confirmed: bool = False


class TableMapping(DomainModel):
    """What the columns of one table mean. A person can confirm it."""

    record: str
    document: str
    layout: Layout
    kind: str
    columns: list[Column]
    confirmed: bool = False
    type: str = ""  # the type of the things in the table
    targets: dict[str, str] = Field(default_factory=dict)  # type by column


class Proposal(DomainModel):
    ontology: Ontology
    subjects: dict[str, KnownSubject]  # by document
    tables: dict[str, TableMapping]  # by evidence record
    support: dict[str, list[str]]  # item to evidence records
    notes: list[str]
