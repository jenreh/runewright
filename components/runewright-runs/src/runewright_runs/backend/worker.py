"""The program that carries out runs, one after the other.

It does not depend on a browser or on the web server. If it stops, another worker takes
over its run after ``GIVEN_UP_AFTER``.
"""

import asyncio
import logging
import time
import traceback
from collections.abc import Callable
from contextlib import suppress
from typing import Final

from runewright.proposing import ProposalError

from runewright_runs.backend.control import Control, Halt, HaltedError
from runewright_runs.backend.jobs import Jobs
from runewright_runs.backend.models import (
    End,
    Job,
    RunLostError,
    RunStatus,
    StopReason,
    Wish,
)
from runewright_runs.backend.queue import RunQueue

logger = logging.getLogger(__name__)

_HALTS: Final = {
    Halt.PAUSE: End(status=RunStatus.PAUSED),
    Halt.END: End(status=RunStatus.ENDED),
    Halt.LIMIT: End(status=RunStatus.STOPPED, reason=StopReason.LIMIT),
    Halt.MODEL: End(status=RunStatus.STOPPED, reason=StopReason.MODEL),
    Halt.LEAVE: End(status=RunStatus.WAITING),
}
"""What becomes of a run that has to stop."""


class RunWorker:
    """Takes runs from the table."""

    def __init__(
        self, queue: RunQueue, jobs: Jobs, name: str, *, report_seconds: float = 1
    ) -> None:
        """Connect the worker. Its *name* must be different from all others."""
        self._queue = queue
        self._jobs = jobs
        self._name = name
        self._report_seconds = report_seconds
        self._control: Control | None = None
        self._is_leaving = asyncio.Event()

    def leave(self) -> None:
        """Stop after the passages that are open now."""
        self._is_leaving.set()
        if self._control:
            self._control.stop(Halt.LEAVE)

    async def run(self, *, every: float = 1) -> None:
        """Work until somebody calls ``leave``. Look for a run *every* few seconds."""
        last_problem = ""
        while not self._is_leaving.is_set():
            has_worked, problem = False, ""
            try:
                has_worked = await self.work()
            except Exception as error:  # noqa: BLE001 - e.g., the database is away
                problem = _where(error)
            if problem and problem != last_problem:
                logger.error("The worker cannot look for runs: %s", problem)
            last_problem = problem
            if not has_worked:
                await _is_set_within(self._is_leaving, every)

    async def work(self) -> bool:
        """Carry out one run. Return whether there was one."""
        job = await self._queue.take(self._name)
        if job is None:
            return False
        logger.info("Run %d begins", job.id)
        started = time.monotonic()
        control = self._control = Control(job.spent, job.cost_limit)
        if self._is_leaving.is_set():  # Somebody asked for it while the run was taken.
            control.stop(Halt.LEAVE)

        def seconds() -> float:
            return job.seconds + time.monotonic() - started

        is_done = asyncio.Event()
        work = asyncio.create_task(self._carry_out(job, control))
        reports = asyncio.create_task(
            self._report(job, control, seconds, is_done, work)
        )
        try:
            await asyncio.wait([work])
        finally:
            work.cancel()  # Only does something if the worker itself is cancelled.
            self._control = None
            is_done.set()
            await reports
        end = End() if work.cancelled() else work.result()
        try:
            status = await self._queue.close(
                job.id,
                self._name,
                end,
                control.problem,
                spent=control.spent,
                seconds=seconds(),
            )
        except RunLostError:
            logger.warning("Run %d has another worker now, or it is gone", job.id)
            await self._jobs.clean_up(job)
        else:
            logger.info("Run %d is %s now", job.id, status)
        return True

    async def _carry_out(self, job: Job, control: Control) -> End:
        """Return what becomes of the run."""
        end = End()
        try:
            await self._jobs.carry_out(job, self._name, control)
        except* RunLostError:
            pass  # The run is not closed then.
        except* HaltedError:
            if control.halt and control.halt is not Halt.LOST:
                end = _HALTS[control.halt]
        except* ProposalError:
            end = End(status=RunStatus.STOPPED, reason=StopReason.NOTHING)
        except* Exception as group:
            # The message of an error can quote a document, so only its place is logged.
            logger.error("Run %d failed: %s", job.id, _where(group))  # noqa: TRY400
            end = End(status=RunStatus.STOPPED, reason=StopReason.ERROR)
        return end

    async def _report(
        self,
        job: Job,
        control: Control,
        seconds: Callable[[], float],
        is_done: asyncio.Event,
        work: asyncio.Task[End],
    ) -> None:
        """Say that the worker is still there, and take over what a person wants."""
        while not await _is_set_within(is_done, self._report_seconds):
            try:
                order = await self._queue.report(
                    job.id, self._name, spent=control.spent, seconds=seconds()
                )
            except RunLostError:
                control.stop(Halt.LOST)
                # No answer can be stored any more, so none is worth the wait.
                work.cancel()
                return
            except Exception as error:  # noqa: BLE001 - the next report can work again
                logger.warning("Run %d: no report: %s", job.id, _where(error))
                continue
            if order.wish:
                control.stop(Halt(Wish(order.wish)))
            control.set_limit(order.cost_limit)


async def _is_set_within(event: asyncio.Event, seconds: float) -> bool:
    """Wait for an event, but not longer than this."""
    with suppress(TimeoutError):
        await asyncio.wait_for(event.wait(), seconds)
    return event.is_set()


def _where(error: BaseException) -> str:
    """Return the type and the place of an error, but not its message."""
    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    places = traceback.extract_tb(error.__traceback__)
    place = f" in {places[-1].name}, line {places[-1].lineno}" if places else ""
    return f"{type(error).__name__}{place}"
