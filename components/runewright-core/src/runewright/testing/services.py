"""Run a test: read each passage several times and measure the results."""

import asyncio
from typing import Any, Protocol

from pydantic import BaseModel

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

    async def ask[T: BaseModel](
        self, instructions: str, text: str, output_type: type[T], run: int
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


async def evaluate(
    ontology: Ontology,
    evidence: dict[str, Evidence],
    testset: TestSet,
    model: Model,
    *,
    half: Half = "improve",
    runs: int = 3,
    workers: int = 8,
) -> Report:
    """Test *ontology* with *model* on one half of the test set."""
    _check_marks(ontology, evidence, testset)
    marked: list[Passage] = [p for p in testset.passages if p.half == half]
    if not marked:
        raise TestSetError(f"the test set has no passage in the half {half}")
    output_type = output_model(ontology)
    limit = asyncio.Semaphore(workers)

    async def read(record: Evidence, run: int) -> Reading | None:
        subject = testset.subjects.get(record.document_id) or Subject(
            name=record.document_id
        )
        async with limit:
            answer = await model.ask(
                instructions(ontology, subject), passage(record), output_type, run
            )
        if answer is None:
            return None
        return check_extraction(ontology, record, subject, _extraction(answer), run)

    async with asyncio.TaskGroup() as group:
        tasks = [
            group.create_task(read(evidence[p.record], run))
            for p in marked
            for run in range(runs)
        ]
    results = [task.result() for task in tasks]
    readings = [r for r in results if r is not None]
    return Report(
        ontology=ontology.id,
        version=ontology.version,
        digest=ontology.digest(),
        model=model.name,
        half=half,
        runs=runs,
        passages=len(marked),
        failed=len(results) - len(readings),
        measures=measure(ontology, readings, testset),
        suggestions=suggest(ontology, readings, testset),
        lost_values=[v for r in readings for v in r.lost_values],
    )
