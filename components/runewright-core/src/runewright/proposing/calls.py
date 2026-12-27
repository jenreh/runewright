"""Call the model, a few calls at a time."""

import asyncio
from collections.abc import Coroutine, Sequence
from typing import Any, Protocol

from pydantic import BaseModel


class Model(Protocol):
    async def ask[T: BaseModel](
        self, instructions: str, text: str, output_type: type[T], run: int
    ) -> T | None: ...


class Limited:
    def __init__(self, model: Model, workers: int) -> None:
        self.model = model
        self.limit = asyncio.Semaphore(workers)

    async def ask[T: BaseModel](
        self, instructions: str, text: str, output_type: type[T], run: int = 0
    ) -> T | None:
        async with self.limit:
            return await self.model.ask(instructions, text, output_type, run)


async def gather[T](calls: Sequence[Coroutine[Any, Any, T]]) -> list[T]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(call) for call in calls]
    return [task.result() for task in tasks]
