"""The projects of the signed-in person."""

import logging
from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import reflex as rx
from appkit_commons.registry import service_registry
from appkit_user.authentication.decorators import is_authenticated
from appkit_user.authentication.states import UserSession
from reflex.event import EventSpec
from runewright_ui.texts import text

from runewright_projects.backend.models import Member, Project
from runewright_projects.backend.overview import Activity, Card, activities, cards
from runewright_projects.backend.services import ProjectService

logger = logging.getLogger(__name__)


class ProjectsState(UserSession):
    """The projects of the signed-in person and the people in them."""

    projects: list[Project] = []
    team: list[Member] = []
    activities: list[Activity] = []
    is_loading: bool = True

    @rx.var
    def cards(self) -> list[Card]:
        """What the page shows of each project."""
        return cards(self.projects, self.team)

    @rx.event
    @is_authenticated
    async def load_projects(self) -> AsyncGenerator[EventSpec]:
        """Show all projects of the person."""
        try:
            await self._load()
        except Exception:
            logger.exception("Failed to load the projects")
            yield rx.toast.error(text("error.load"))
        finally:
            self.is_loading = False

    @property
    def _service(self) -> ProjectService:
        return service_registry().get(ProjectService)

    async def _load(self) -> None:
        me = self.user_id
        self.projects = await self._service.mine(me)
        self.team = await self._service.team(me)
        self.activities = activities(self.projects, self.team, me, datetime.now(UTC))
