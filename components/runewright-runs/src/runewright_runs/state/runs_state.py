"""What runs in the open project, for the dock and the page Runs."""

import logging
import re
from datetime import UTC, datetime
from typing import Final

import reflex as rx
from appkit_auth.public_path import strip_public_prefix
from appkit_commons.registry import service_registry
from appkit_user.authentication.decorators import is_authenticated
from appkit_user.authentication.states import UserSession
from runewright_projects import ProjectNotFoundError

from runewright_runs.backend import overview
from runewright_runs.backend.models import Run, RunNotFoundError, Snapshot
from runewright_runs.backend.overview import (
    Dock,
    HistoryRow,
    LimitRow,
    Page,
    StepCard,
)
from runewright_runs.backend.services import RunService

logger = logging.getLogger(__name__)

_ADDRESS: Final = re.compile(r"/p/([^/]+)/(runs)?(?:/(\d+))?")

_OFTEN: Final = 2
"""So many seconds the page is late while a run works."""

_SELDOM: Final = 20


class RunsState(UserSession):
    """The last run, and the one that the page shows."""

    slug: str = ""
    """The address of the project that the runs belong to."""

    is_loading: bool = True
    is_missing: bool = False
    """Whether the address names a run that the project does not have."""

    # They stay on the server, because the browser only needs the texts.
    _seen: Snapshot = Snapshot()
    _earlier: list[Run] = []

    @rx.var
    def dock(self) -> Dock:
        """What the dock says."""
        return overview.dock(self._seen, datetime.now(UTC))

    @rx.var
    def page(self) -> Page | None:
        """The run that is open, or nothing if there is none."""
        if self.is_missing:
            return None
        return overview.page(self._seen, datetime.now(UTC))

    @rx.var
    def steps(self) -> list[StepCard]:
        """Where the project is."""
        return overview.steps(self._seen)

    @rx.var
    def limits(self) -> list[LimitRow]:
        """The limits with the last results."""
        return overview.limits(self._seen)

    @rx.var
    def measured_version(self) -> str:
        """The version that the limits are about, or nothing."""
        return overview.measured_version(self._seen)

    @rx.var
    def history(self) -> list[HistoryRow]:
        """All runs, the last one first."""
        return overview.history(self._earlier, datetime.now(UTC))

    @rx.var
    def shows_other_run(self) -> bool:
        """Whether a run is active that the page does not show."""
        last, run = self._seen.last, self._seen.run
        return bool(last and last.is_active and (self.is_missing or run != last))

    @rx.var
    def can_edit(self) -> bool:
        """This only hides buttons. The service checks the role again."""
        return self._seen.can_edit

    @rx.var
    def seconds(self) -> int:
        """After so many seconds the page looks again."""
        last = self._seen.last
        return _OFTEN if last and last.is_working else _SELDOM

    @rx.event
    @is_authenticated
    async def refresh(self) -> None:
        """Read the runs again. The page sends this when it loads and by a timer."""
        await self._load()

    @property
    def _service(self) -> RunService:
        return service_registry().get(RunService)

    async def _load(self) -> None:
        """Read the runs of the project in the address."""
        found = _ADDRESS.match(strip_public_prefix(self.router.url.path))
        if found is None:
            return
        self.slug, is_page, number = found.groups()
        try:
            await self._look(int(number or 0))
            self._earlier = (
                await self._service.earlier(self.user_id, self.slug) if is_page else []
            )
        except ProjectNotFoundError:
            # The frame says that the person cannot see this project.
            self._seen, self._earlier = Snapshot(), []
        except Exception:
            # The frame says that the database does not answer.
            logger.exception("Failed to look at the runs of a project")
            return
        self.is_loading = False

    async def _look(self, run_id: int) -> None:
        self.is_missing = False
        try:
            self._seen = await self._service.look(self.user_id, self.slug, run_id)
        except RunNotFoundError:
            self._seen = await self._service.look(self.user_id, self.slug)
            self.is_missing = True
