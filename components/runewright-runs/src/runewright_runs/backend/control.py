"""Tells a job when it has to stop."""

import asyncio
from collections.abc import Sequence
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel
from runewright.models import ModelError


class Halt(StrEnum):
    """Why a job stops before it is done."""

    PAUSE = "pause"
    END = "end"
    LIMIT = "limit"
    MODEL = "model"
    LEAVE = "leave"
    """The worker itself is stopped, so another one goes on."""

    LOST = "lost"
    """Another worker has the run already."""


class HaltedError(Exception):
    """A job has stopped, and everything that was open is stored."""


class Model(Protocol):
    """A model that a job asks, see ``StructuredModel`` of the core."""

    name: str

    async def ask[T: BaseModel](  # noqa: PLR0917 - one call of a model
        self,
        instructions: str,
        text: str,
        output_type: type[T],
        run: int,
        earlier: Sequence[tuple[BaseModel, str]] = (),
    ) -> T | None: ...


class Control:
    """The cost of a job and the reason to stop it."""

    def __init__(self, spent: float, cost_limit: float) -> None:
        self.spent = spent
        self.cost_limit = cost_limit
        self.halt: Halt | None = None
        self.problem = ""

    def pay(self, cost: Decimal) -> None:
        """Note the price of a call. The limit stops the job after this page."""
        self.spent += float(cost)
        self.set_limit(self.cost_limit)

    def set_limit(self, cost_limit: float) -> None:
        """Take over the limit, which a person can change while the job runs."""
        self.cost_limit = cost_limit
        if self.spent >= cost_limit:
            self.stop(Halt.LIMIT)

    def stop(self, why: Halt) -> None:
        """Let the job stop. The first reason counts, except if the run is lost."""
        if self.halt is None or why is Halt.LOST:
            self.halt = why

    def fail(self, problem: str) -> None:
        """Stop because the model does not answer."""
        self.problem = problem
        self.stop(Halt.MODEL)


class Gate:
    """A model that takes no new call once the job has to stop.

    The open calls are paid already. So the gate waits until their answers are stored,
    and only then ends the job.
    """

    def __init__(self, model: Model, control: Control) -> None:
        self.name = model.name
        self._model = model
        self._control = control
        self._open = 0
        self._is_quiet = asyncio.Event()
        self._is_quiet.set()

    async def ask[T: BaseModel](  # noqa: PLR0917 - one call of a model
        self,
        instructions: str,
        text: str,
        output_type: type[T],
        run: int,
        earlier: Sequence[tuple[BaseModel, str]] = (),
    ) -> T | None:
        """Ask the model, or raise ``HaltedError``."""
        if self._control.halt:
            await self._end()
        self._open += 1
        self._is_quiet.clear()
        try:
            return await self._model.ask(instructions, text, output_type, run, earlier)
        except ModelError as error:
            self._control.fail(str(error))
        finally:
            self._open -= 1
            if not self._open:
                self._is_quiet.set()
        return await self._end()

    async def _end(self) -> None:
        await self._is_quiet.wait()
        raise HaltedError
