"""The worker of the app with a stand-in for the model, so a run costs nothing.

It needs a moment for each passage, so that a test can see a run that works.
"""

import asyncio
from collections.abc import Callable, Sequence
from decimal import Decimal

from pydantic import BaseModel
from runewright_runs.backend.models import Job

from tests.support.runs import StandIn

from runewright_app.alone import configure
from runewright_app.main import app  # noqa: F401 - it knows the tables of all packages
from runewright_app.worker import main

_SECONDS = 0.4


class SlowStandIn(StandIn):
    async def ask[T: BaseModel](  # noqa: PLR0917 - the signature of a model
        self,
        instructions: str,
        text: str,
        output_type: type[T],
        run: int,
        earlier: Sequence[tuple[BaseModel, str]] = (),
    ) -> T | None:
        await asyncio.sleep(_SECONDS)
        return await super().ask(instructions, text, output_type, run, earlier)


class StandInModels:
    async def connect(
        self,
        job: Job,  # noqa: ARG002
        on_cost: Callable[[Decimal], None],
    ) -> SlowStandIn:
        return SlowStandIn(on_cost)

    def delete_project(self, project_id: int) -> None:
        """Nothing is kept."""


if __name__ == "__main__":
    asyncio.run(main(configure().runs, StandInModels()))
