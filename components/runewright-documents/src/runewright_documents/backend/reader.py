"""Read a file in a process of its own.

A file comes from outside and can be made to attack the library that opens it. The
process therefore gets no settings of the app, and it ends after a fixed time.
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Final

from pydantic import ValidationError

from runewright_documents.backend.models import Found, ReadingProblem

logger = logging.getLogger(__name__)

LONGEST_READING: Final = 300
"""Seconds."""

_PROGRAM: Path = Path(__file__).with_name("reading_program.py")


class ReadingFailedError(Exception):
    """The file cannot be read."""

    def __init__(self, problem: ReadingProblem) -> None:
        super().__init__(problem)
        self.problem = problem


async def read_file(path: Path, seconds: float = LONGEST_READING) -> Found:
    """Return the pages and records of a file, or raise ``ReadingFailedError``."""
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",  # without the folder and the variables of the app
        "-X",
        "utf8",
        str(_PROGRAM),
        str(path.resolve()),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        # What a library complains about can quote the document, so nobody logs it.
        stderr=asyncio.subprocess.DEVNULL,
        env={},
        cwd=path.parent,
    )
    try:
        async with asyncio.timeout(seconds):
            output, _ = await process.communicate()
    except TimeoutError:
        raise ReadingFailedError(ReadingProblem.TOO_SLOW) from None
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode:
        logger.warning("A file could not be read, exit code %d", process.returncode)
        raise ReadingFailedError(ReadingProblem.DAMAGED)
    try:
        return await asyncio.to_thread(Found.model_validate_json, output)
    except ValidationError:
        raise ReadingFailedError(ReadingProblem.DAMAGED) from None
