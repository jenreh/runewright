"""What is left of a run when it ends."""

from runewright.ontology import Ontology
from runewright.testing import Reading, measure
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_runs.backend.entities import RunEntity
from runewright_runs.backend.models import RunKind
from runewright_runs.backend.repository import reading_repo


async def measure_run(session: AsyncSession, run: RunEntity) -> None:
    """Compare what a run has read so far with the limits of the concept."""
    if run.kind != RunKind.READ:
        return
    readings = [
        Reading.model_validate(row.reading)
        for row in await reading_repo.find_by_run(session, run.id)
        if row.reading
    ]
    if readings:
        measures = measure(Ontology.model_validate(run.ontology), readings)
        run.measures = [each.model_dump() for each in measures]
