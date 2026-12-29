"""The program that carries out the runs: ``python -m app.worker``.

The app starts it as a child. It does not load Reflex, so it needs little memory, and a
long run never slows down a page.
"""

import asyncio
import logging
import os
import signal
from typing import Final
from uuid import uuid4

from appkit_commons.configuration.logging import init_logging
from runewright_models import ModelService
from runewright_runs.backend.connection import Models
from runewright_runs.backend.jobs import Connection, Jobs
from runewright_runs.backend.queue import RunQueue
from runewright_runs.backend.worker import RunWorker

from app.configuration import configure
from app.runs import ProjectDocuments

logger = logging.getLogger(__name__)

_LAST_ANSWERS: Final = 60
"""So many seconds the worker waits for answers that are paid already."""


async def wait_for_parent_to_end(*, every: float = 2) -> None:
    """Return when the program that started this one is gone, even if it was killed."""
    parent = os.getppid()
    while os.getppid() == parent:  # noqa: ASYNC110 - nothing tells a child about it
        await asyncio.sleep(every)


async def main(models: Connection | None = None) -> None:
    """Work until the app ends or somebody stops this program.

    Args:
        models: A test gives a stand-in here, because it never asks a real model.
    """
    settings = configure().app.runs
    queue = RunQueue()
    jobs = Jobs(
        queue,
        ProjectDocuments(),
        models or Models(ModelService(local_hosts=settings.local_hosts), settings),
        at_once=settings.passages_at_once,
    )
    worker = RunWorker(queue, jobs, f"{os.getpid()}-{uuid4().hex[:8]}")
    loop = asyncio.get_running_loop()

    def leave() -> None:
        worker.leave()
        # Another worker takes over the run if the last answers take too long.
        loop.call_later(_LAST_ANSWERS, os._exit, 1)

    for each in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(each, leave)
    watch = asyncio.create_task(wait_for_parent_to_end())
    watch.add_done_callback(lambda task: None if task.cancelled() else leave())
    logger.info("The worker waits for runs")
    await worker.run()
    watch.cancel()


if __name__ == "__main__":
    init_logging(configure())
    asyncio.run(main())
