"""The open project and the people who have it open."""

import logging
from collections.abc import AsyncGenerator
from typing import Final

import reflex as rx
from appkit_commons.registry import service_registry
from appkit_user.authentication.decorators import is_authenticated
from appkit_user.authentication.states import UserSession
from reflex.event import EventSpec
from runewright_projects import (
    Project,
    ProjectNotFoundError,
    ProjectService,
    Visitor,
)
from runewright_ui.addresses import place as path_in_app
from runewright_ui.texts import text

from runewright_app.navigation import Place, place_of

logger = logging.getLogger(__name__)

_OFFERED: Final = 5


class FrameState(UserSession):
    """What the header shows on every page of a project."""

    project: Project | None = None
    projects: list[Project] = []
    visitors: list[Visitor] = []
    """The other people who have the project open."""
    is_missing: bool = False
    query: str = ""

    @rx.var
    def offered(self) -> list[Project]:
        """The last projects, or the ones whose name fits the search."""
        query = self.query.strip().casefold()
        return [p for p in self.projects if query in p.name.casefold()][:_OFFERED]

    @rx.event
    def search(self, query: str) -> None:
        """Look for a project in the list of the header."""
        # Mantine sends None when the list closes.
        self.query = query or ""

    @rx.event
    @is_authenticated
    async def refresh(self) -> AsyncGenerator[EventSpec]:
        """Read the open project again, and note that the person is here.

        An open page sends this when it loads and every 20 seconds.
        """
        place = place_of(path_in_app(self.router.url.path))
        if place is None:
            return
        try:
            await self._show(place)
        except Exception:
            logger.exception("Failed to refresh the frame of a project")
            yield rx.toast.error(text("error.load"))

    async def _show(self, place: Place) -> None:
        projects = service_registry().get(ProjectService)
        me = self.user_id
        try:
            here = await projects.arrive(me, *place)
            self.visitors = [each for each in here if each.user_id != me]
            self.project = await projects.open(me, place.slug)
            self.is_missing = False
        except ProjectNotFoundError:
            self.project, self.visitors, self.is_missing = None, [], True
        self.projects = await projects.mine(me)
