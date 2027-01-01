"""Keeps the program of the worker running next to the app."""

import asyncio
import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager, suppress

logger = logging.getLogger(__name__)

_LEAVE: float = 1
"""Reflex ends the app two seconds after it asks it to stop."""


@asynccontextmanager
async def keep_running(
    command: Sequence[str], *, message: bytes = b"", pause: float = 5
) -> AsyncGenerator[None]:
    """Run a program as long as the app runs, and start it again if it stops.

    A program that cannot start does not stop the app. The runs wait then, and the page
    says so.

    Args:
        command: The program with its arguments, which everybody on the computer sees.
        message: What the program reads from its standard input at each start.
        pause: So many seconds pass before a new start.
    """
    task = asyncio.create_task(_repeat(command, message, pause))
    try:
        yield
    finally:
        task.cancel()
        await asyncio.wait([task])


async def _repeat(command: Sequence[str], message: bytes, pause: float) -> None:
    while True:
        try:
            # Ctrl+C in a terminal reaches only the app, which then asks the program.
            process = await asyncio.create_subprocess_exec(
                *command, stdin=asyncio.subprocess.PIPE, start_new_session=True
            )
        except OSError:
            logger.exception("The worker could not be started")
        else:
            try:
                await process.communicate(message)
                code = process.returncode
            except asyncio.CancelledError:
                await _ask_to_leave(process)
                raise
            logger.error("The worker stopped with code %d", code)
        await asyncio.sleep(pause)


async def _ask_to_leave(process: asyncio.subprocess.Process) -> None:
    """Let the program end what it does. It does not need the app for this."""
    with suppress(ProcessLookupError):
        process.terminate()
    with suppress(TimeoutError):
        async with asyncio.timeout(_LEAVE):
            await process.wait()
