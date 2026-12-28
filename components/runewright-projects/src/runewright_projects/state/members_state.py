"""The members of a project, and its end."""

import logging
from collections.abc import Awaitable
from typing import Any

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from reflex.event import EventSpec
from runewright_ui.texts import text

from runewright_projects.backend.models import (
    Member,
    ProjectNotFoundError,
    ProjectRefusedError,
    Role,
)
from runewright_projects.state.projects_state import ProjectsState

logger = logging.getLogger(__name__)


class MembersState(ProjectsState):
    """The dialogs in which an owner manages a project."""

    dialog: str = ""
    """``people`` or ``delete``."""
    chosen: str = ""
    """The address of the project that the dialog is about."""

    form_version: int = 0
    """A new version empties the form for the next invitation."""
    email_error: str = ""
    name_error: str = ""

    @rx.var
    def choices(self) -> list[dict[str, str]]:
        """The projects for a list to choose from."""
        return [{"value": p.slug, "label": p.name} for p in self.projects]

    @rx.var
    def people(self) -> list[Member]:
        """The members of the chosen project."""
        return [member for member in self.team if member.project == self.chosen]

    @rx.var
    def chosen_name(self) -> str:
        """The name of the chosen project."""
        return next((p.name for p in self.projects if p.slug == self.chosen), "")

    @rx.var
    def is_owner(self) -> bool:
        """Whether the person owns the chosen project. This only hides buttons."""
        return any(p.role == Role.OWNER for p in self.projects if p.slug == self.chosen)

    @rx.event
    def invite_people(self) -> None:
        """Open the dialog with the members of the first project of the person."""
        own = [p for p in self.projects if p.role == Role.OWNER]
        for project in (own or self.projects)[:1]:
            self._open("people", project.slug)

    @rx.event
    def choose_project(self, slug: str) -> None:
        """Show the members of another project."""
        self._open("people", slug)

    @rx.event
    def ask_to_delete(self) -> None:
        """Open the dialog that asks for the name of the chosen project."""
        self._open("delete", self.chosen)

    @rx.event
    def close(self) -> None:
        """Close the dialog."""
        self._open("")

    @rx.event
    @is_authenticated
    async def invite(self, form: dict[str, Any]) -> None:
        """Add a person to the chosen project."""
        email, role = form.get("email", ""), Role(form.get("role"))
        self.email_error = await self._try(
            self._service.invite(self.user_id, self.chosen, email, role)
        )
        if not self.email_error:
            self.form_version += 1

    @rx.event
    @is_authenticated
    async def set_role(self, member_id: int, role: str) -> EventSpec | None:
        """Give a member of the chosen project another role."""
        error = await self._try(
            self._service.set_role(self.user_id, self.chosen, member_id, Role(role))
        )
        return rx.toast.error(error) if error else None

    @rx.event
    @is_authenticated
    async def remove_member(self, member_id: int) -> EventSpec | None:
        """Take a person out of the chosen project."""
        error = await self._try(
            self._service.remove_member(self.user_id, self.chosen, member_id)
        )
        return rx.toast.error(error) if error else None

    @rx.event
    @is_authenticated
    async def delete(self, form: dict[str, Any]) -> EventSpec | None:
        """Delete the chosen project if its name was typed."""
        name = form.get("name", "")
        self.name_error = await self._try(
            self._service.delete(self.user_id, self.chosen, name)
        )
        if self.name_error:
            return None
        self._open("")
        return rx.toast.success(text("projects.deleted", name=name.strip()))

    def _open(self, dialog: str, slug: str = "") -> None:
        self.dialog, self.chosen = dialog, slug
        self.email_error = self.name_error = ""

    async def _try(self, action: Awaitable[None]) -> str:
        """Do what only an owner may do. Return why it failed, or nothing."""
        try:
            await action
            await self._load()
        except ProjectNotFoundError:
            return text("projects.not_found")
        except ProjectRefusedError as refused:
            return text(f"projects.refused.{refused.reason}")
        except Exception:
            logger.exception("Failed to change a project")
            return text("error.save")
        return ""
