"""The test set, what one reading of a passage gave, and the report."""

from typing import Literal

from pydantic import Field, field_validator

from runewright.base import DomainModel

type Half = Literal["improve", "confirm"]


class TestSetError(Exception):
    """A test set or report cannot be read, or does not fit the other inputs."""

    __test__ = False


# ── Test set ───────────────────────────────────────────────────────────────


class Subject(DomainModel):
    """The thing that a document describes."""

    name: str
    aliases: list[str] = Field(default_factory=list)
    many: bool = False  # the document describes many things


class MarkedThing(DomainModel):
    name: str
    type: list[str] = Field(min_length=1)  # every type that is accepted
    aliases: list[str] = Field(default_factory=list)

    @field_validator("type", mode="before")
    @classmethod
    def _one_or_more(cls, value: object) -> object:
        return [value] if isinstance(value, str) else value


class MarkedRelation(DomainModel):
    source: str
    relation: str
    target: str


class Passage(DomainModel):
    record: str  # the id of the evidence record
    half: Half
    things: list[MarkedThing] = Field(default_factory=list)
    relations: list[MarkedRelation] = Field(default_factory=list)


class TestSet(DomainModel):
    __test__ = False

    subjects: dict[str, Subject] = Field(default_factory=dict)  # by document id
    passages: list[Passage] = Field(min_length=1)


# ── What the model answered ────────────────────────────────────────────────


class FoundThing(DomainModel):
    name: str
    type: str
    quote: str
    attributes: dict[str, str] = Field(default_factory=dict)


class FoundRelation(DomainModel):
    source: str
    rel_type: str
    target: str
    quote: str


class Extraction(DomainModel):
    entities: list[FoundThing] = Field(default_factory=list)
    relations: list[FoundRelation] = Field(default_factory=list)


# ── What is left of it after the rules ─────────────────────────────────────


class ReadThing(DomainModel):
    name: str
    type: str


class ReadRelation(DomainModel):
    source: str
    rel_type: str
    target: str
    turned: bool = False  # the model named the opposite direction


class RefusedRelation(DomainModel):
    source: str
    rel_type: str
    target: str
    reason: str


class LostValue(DomainModel):
    type: str
    attribute: str
    item: str


class Reading(DomainModel):
    """What one run got from one passage, from one reading or several joined ones."""

    record: str
    document: str
    run: int = 0
    things: list[ReadThing] = Field(default_factory=list)
    relations: list[ReadRelation] = Field(default_factory=list)
    refused: list[RefusedRelation] = Field(default_factory=list)
    lost_values: list[LostValue] = Field(default_factory=list)
    quotes: int = 0
    exact_quotes: int = 0


# ── Report ─────────────────────────────────────────────────────────────────


class Measure(DomainModel):
    code: str
    label: str
    value: float | None  # None if there is nothing to count
    limit: float | None = None
    at_least: bool = True

    @property
    def met(self) -> bool | None:
        if self.value is None:
            return None
        if self.limit is None:
            return True
        return self.value >= self.limit if self.at_least else self.value <= self.limit


class Suggestion(DomainModel):
    code: str
    message: str


class Report(DomainModel):
    ontology: str
    version: str
    digest: str
    model: str
    half: Half
    runs: int
    readings: int = 1  # joined in each run
    passages: int
    failed: int
    measures: list[Measure]
    suggestions: list[Suggestion]
    lost_values: list[LostValue]

    @property
    def passed(self) -> bool:
        return not self.failed and all(m.met is not False for m in self.measures)
