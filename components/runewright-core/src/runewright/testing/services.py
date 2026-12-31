"""Run a test: read each passage in several runs and measure the results."""

import asyncio
from collections.abc import Sequence
from typing import Any, Protocol

from pydantic import BaseModel
from runic.rag.extraction.ontology_extractor import ask_again

from runewright.evidence import Evidence
from runewright.ontology import Ontology, output_model
from runewright.testing.domain import (
    Extraction,
    FoundRelation,
    FoundThing,
    Half,
    Passage,
    Reading,
    Report,
    Subject,
    TestSet,
    TestSetError,
)
from runewright.testing.measures import measure
from runewright.testing.prompt import instructions, passage
from runewright.testing.rules import check_extraction
from runewright.testing.suggestions import suggest


class Model(Protocol):
    name: str

    async def ask[T: BaseModel](  # noqa: PLR0917 - one call of a model
        self,
        instructions: str,
        text: str,
        output_type: type[T],
        run: int,
        earlier: Sequence[tuple[BaseModel, str]] = (),
    ) -> T | None: ...


def _check_marks(
    ontology: Ontology, evidence: dict[str, Evidence], testset: TestSet
) -> None:
    types = {t.name for t in ontology.usable_types()}
    relations = {r.name for r in ontology.usable_relations()}
    problems = [p.record for p in testset.passages if p.record not in evidence]
    if problems:
        raise TestSetError(f"no evidence record for {', '.join(problems)}")
    unknown = {k for p in testset.passages for m in p.things for k in m.type} - types
    unknown |= {r.relation for p in testset.passages for r in p.relations} - relations
    if unknown:
        raise TestSetError(f"the ontology does not have {', '.join(sorted(unknown))}")
    records = [p.record for p in testset.passages]
    if len(records) != len(set(records)):
        raise TestSetError("a passage is marked twice")


def _extraction(answer: Any) -> Extraction:
    def values(item: Any) -> dict[str, str]:
        pairs = [(v.name, v.value) for v in getattr(item, "attributes", [])]
        pairs.append(("value", getattr(item, "value", "")))
        return {name: value.strip() for name, value in pairs if value.strip()}

    return Extraction(
        entities=[
            FoundThing(
                name=e.name.strip(), type=e.type, quote=e.quote, attributes=values(e)
            )
            for e in answer.entities
        ],
        relations=[
            FoundRelation(
                source=r.source.strip(),
                rel_type=r.rel_type,
                target=r.target.strip(),
                quote=r.quote,
            )
            for r in answer.relations
        ],
    )


def _join(answers: list[Extraction]) -> Extraction:
    return Extraction(
        entities=[t for a in answers for t in a.entities],
        relations=[r for a in answers for r in a.relations],
    )


class PassageReader:
    """Reads single passages with an ontology, as runic does it later.

    Each reading joins several answers for a passage. Every further one is asked for
    what the ones before missed.
    """

    def __init__(self, ontology: Ontology, model: Model, *, readings: int = 1) -> None:
        self._ontology = ontology
        self._model = model
        self._readings = readings
        self._output_type = output_model(ontology)

    async def read(
        self, record: Evidence, subject: Subject, run: int = 0
    ) -> tuple[Reading | None, bool]:
        """Return what the answers give together, and whether one of them failed."""
        task, text = instructions(self._ontology, subject), passage(record)
        answers: list[Extraction] = []
        earlier: list[tuple[BaseModel, str]] = []
        while len(answers) < self._readings:
            answer = await self._model.ask(task, text, self._output_type, run, earlier)
            if answer is None:
                break
            answers.append(_extraction(answer))
            earlier.append((answer, ask_again(_join(answers))))
        found = _join(answers)
        reading = check_extraction(self._ontology, record, subject, found, run)
        return reading if answers else None, len(answers) < self._readings


async def evaluate(
    ontology: Ontology,
    evidence: dict[str, Evidence],
    testset: TestSet,
    model: Model,
    *,
    half: Half = "improve",
    runs: int = 3,
    readings: int = 2,
    workers: int = 8,
) -> Report:
    """Test *ontology* with *model* on one half of the test set.

    Each run joins *readings* answers for a passage.
    """
    _check_marks(ontology, evidence, testset)
    marked: list[Passage] = [p for p in testset.passages if p.half == half]
    if not marked:
        raise TestSetError(f"the test set has no passage in the half {half}")
    reader = PassageReader(ontology, model, readings=readings)
    limit = asyncio.Semaphore(workers)

    async def read(record: Evidence, run: int) -> tuple[Reading | None, bool]:
        subject = testset.subjects.get(record.document_id) or Subject(
            name=record.document_id
        )
        async with limit:
            return await reader.read(record, subject, run)

    async with asyncio.TaskGroup() as group:
        tasks = [
            group.create_task(read(evidence[p.record], run))
            for p in marked
            for run in range(runs)
        ]
    results = [reading for task in tasks if (reading := task.result()[0]) is not None]
    return Report(
        ontology=ontology.id,
        version=ontology.version,
        digest=ontology.digest(),
        model=model.name,
        half=half,
        runs=runs,
        readings=readings,
        passages=len(marked),
        failed=sum(task.result()[1] for task in tasks),
        measures=measure(ontology, results, testset),
        suggestions=suggest(ontology, results, testset),
        lost_values=[v for r in results for v in r.lost_values],
    )
