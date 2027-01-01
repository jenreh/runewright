"""The program of the worker runs as long as the app."""

import asyncio
import sys
from pathlib import Path

from runewright_runs.backend.program import keep_running

PROGRAM = """
import signal, sys, time
def end(*_):
    open(sys.argv[1], "a").write("ended ")
    sys.exit()
signal.signal(signal.SIGTERM, end)
open(sys.argv[1], "a").write("started ")
time.sleep({seconds})
"""


async def _wait_for(log: Path, text: str) -> None:
    async with asyncio.timeout(5):
        while not (log.exists() and log.read_text() == text):  # noqa: ASYNC110
            await asyncio.sleep(0.01)


async def test_it_ends_with_the_app(tmp_path) -> None:
    log = tmp_path / "log"
    command = [sys.executable, "-c", PROGRAM.format(seconds=30), str(log)]

    async with keep_running(command):
        await _wait_for(log, "started ")

    await _wait_for(log, "started ended ")


async def test_it_starts_again_if_it_stops(tmp_path) -> None:
    log = tmp_path / "log"
    command = [sys.executable, "-c", PROGRAM.format(seconds=0), str(log)]

    async with keep_running(command, pause=0.01):
        await _wait_for(log, "started started started ")


async def test_the_app_starts_without_it(caplog) -> None:
    async with keep_running(["/no/such/program"], pause=0.01):
        await asyncio.sleep(0.05)

    assert "FileNotFoundError" in caplog.text


async def test_it_gets_its_message_at_each_start(tmp_path) -> None:
    log = tmp_path / "log"
    program = "import sys; open(sys.argv[1], 'a').write(sys.stdin.read())"
    command = [sys.executable, "-c", program, str(log)]

    async with keep_running(command, message=b"secret ", pause=0.01):
        await _wait_for(log, "secret secret ")
