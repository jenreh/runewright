"""What an editor does with a run: pause it, go on, end it, set its limit, delete it."""

import logging
from collections.abc import Awaitable
from typing import Any

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from reflex.event import EventSpec
from runewright.ontology import dump_ontology
from runewright_projects import ProjectNotFoundError
from runewright_ui.addresses import page
from runewright_ui.texts import text

from runewright_runs.backend.models import (
    Refusal,
    RunNotFoundError,
    RunRefusedError,
)
from runewright_runs.backend.offer import refusal_text
from runewright_runs.backend.words import dollars
from runewright_runs.state.runs_state import RunsState

logger = logging.getLogger(__name__)


class ControlState(RunsState):
    """The buttons for the runs. A project has at most one active run."""

    is_limit_open: bool = False
    limit: float = 0
    limit_hint: str = ""
    limit_error: str = ""

    @rx.event
    @is_authenticated
    async def pause(self) -> EventSpec | None:
        """Let the run stop after the passages that are open now."""
        return await self._change(self._service.pause)

    @rx.event
    @is_authenticated
    async def resume(self) -> EventSpec | None:
        """Let the run go on."""
        return await self._change(self._service.resume)

    @rx.event
    @is_authenticated
    async def end(self) -> EventSpec | None:
        """End the run and keep what it has found."""
        return await self._change(self._service.end)

    @rx.event
    @is_authenticated
    async def delete(self, run_id: int) -> EventSpec | None:
        """Delete an earlier run."""
        error = await reason_of(self._service.delete(self.user_id, self.slug, run_id))
        if not error and self.router.url.path.endswith(f"/runs/{run_id}"):
            return rx.redirect(page(f"/p/{self.slug}/runs"))
        await self._load()
        return rx.toast.error(error) if error else None

    @rx.event
    def ask_for_limit(self) -> None:
        """Open the dialog with the cost limit."""
        if run := self._seen.last:
            self.limit, self.limit_error = run.cost_limit, ""
            self.limit_hint = text("run.limit_field_hint", spent=dollars(run.spent))
            self.is_limit_open = True

    @rx.event
    def close_limit(self) -> None:
        """Close the dialog with the cost limit."""
        self.is_limit_open = False

    @rx.event
    @is_authenticated
    async def save_limit(self, form: dict[str, Any]) -> EventSpec | None:
        """Set another limit. A run that stopped at the old one goes on."""
        try:
            limit = float(form.get("limit") or 0)
        except ValueError:
            limit = 0
        error = await self._try(self._service.set_limit, limit)
        self.limit_error = error
        self.is_limit_open = bool(error)

    @rx.event
    @is_authenticated
    async def download(self, run_id: int) -> EventSpec:
        """Send the version that a run has drafted."""
        try:
            ontology = await self._service.ontology(self.user_id, self.slug, run_id)
        except ProjectNotFoundError, RunNotFoundError:
            return rx.toast.error(text("run.missing"))
        return rx.download(
            data=dump_ontology(ontology), filename=f"ontology-{ontology.version}.yaml"
        )

    async def _change(self, action: Any) -> EventSpec | None:
        error = await self._try(action)
        return rx.toast.error(error) if error else None

    async def _try(self, action: Any, *values: Any) -> str:
        """Change the active run. Return why this failed, or nothing."""
        run = self._seen.last
        if run is None:
            return refusal_text(Refusal.TOO_LATE)
        error = await reason_of(action(self.user_id, self.slug, run.id, *values))
        await self._load()
        return error


async def reason_of(action: Awaitable[object]) -> str:
    """Wait for a change. Return why it failed, or nothing."""
    try:
        await action
    except RunRefusedError as refused:
        return refusal_text(refused.reason)
    except ProjectNotFoundError, RunNotFoundError:
        return text("run.missing")
    except Exception:
        logger.exception("Failed to change a run")
        return text("error.save")
    return ""
