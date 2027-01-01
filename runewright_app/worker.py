"""The program that carries out the runs: ``python -m runewright_app.worker``.

The app starts it as a child and sends it the settings. So it does not load Reflex, which
saves memory, and it also works in a host, whose settings it could not read. A long run
never slows down a page.
"""

import asyncio
import json
import logging
import os
import signal
import sys
from typing import Final
from uuid import uuid4

from appkit_commons.database.configuration import DatabaseConfig
from appkit_commons.registry import service_registry
from pydantic import SecretStr
from runewright_models import ModelService
from runewright_runs.backend.connection import Models
from runewright_runs.backend.jobs import Connection, Jobs
from runewright_runs.backend.queue import RunQueue
from runewright_runs.backend.worker import RunWorker
from runewright_runs.configuration import RunsConfig

from runewright_app.runs import ProjectDocuments

logger = logging.getLogger(__name__)

_LAST_ANSWERS: Final = 60
"""So many seconds the worker waits for answers that are paid already."""


FROM_APP: Final = "--settings-from-app"
"""With this argument, the program reads its settings from the standard input."""


def _reveal(value: object) -> str:
    """Write what JSON does not know. Only the worker ever gets this text."""
    return value.get_secret_value() if isinstance(value, SecretStr) else str(value)


def write_settings(runs: RunsConfig) -> bytes:
    """Return what the worker needs to know from the app, also its secrets."""
    database = service_registry().get(DatabaseConfig)
    values = {
        "runs": runs.model_dump(),
        "database": database.model_dump(exclude={"url"}),
    }
    return json.dumps(values, default=_reveal).encode()


def read_settings(message: bytes) -> RunsConfig:
    """Register the database of the app, and return the settings of the runs."""
    values = json.loads(message)
    service_registry().register(DatabaseConfig(**values["database"]))
    return RunsConfig(**values["runs"])


def _load_settings() -> RunsConfig:
    if FROM_APP in sys.argv:
        logging.basicConfig(level=logging.INFO, stream=sys.stdout)
        return read_settings(sys.stdin.buffer.read())
    from runewright_app.alone import configure

    return configure().runs


async def wait_for_parent_to_end(*, every: float = 2) -> None:
    """Return when the program that started this one is gone, even if it was killed."""
    parent = os.getppid()
    while os.getppid() == parent:  # noqa: ASYNC110 - nothing tells a child about it
        await asyncio.sleep(every)


async def main(settings: RunsConfig, models: Connection | None = None) -> None:
    """Work until the app ends or somebody stops this program.

    Args:
        settings: The settings of the runs, with the whole path of the folder.
        models: A test gives a stand-in here, because it never asks a real model.
    """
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
    asyncio.run(main(_load_settings()))
