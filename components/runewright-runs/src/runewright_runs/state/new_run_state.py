"""The dialog "New analysis"."""

import logging
from typing import Any

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from reflex.event import EventSpec
from runewright_projects import ProjectNotFoundError
from runewright_ui.addresses import page
from runewright_ui.texts import text

from runewright_runs.backend.models import (
    LONGEST_GOAL,
    NewRun,
    Options,
    Refusal,
    RunKind,
)
from runewright_runs.backend.offer import Offer, offer, readable, refusal_text
from runewright_runs.state.control_state import reason_of
from runewright_runs.state.runs_state import RunsState

logger = logging.getLogger(__name__)


class NewRunState(RunsState):
    """What a person has chosen so far."""

    is_open: bool = False
    kind: str = RunKind.TYPES.value
    passes: str = "1"
    model: str = ""
    error: str = ""

    _options: Options | None = None
    _chosen: list[int] = []

    @rx.var
    def offer(self) -> Offer:
        """The documents, the cost, and why the run cannot start."""
        if self._options is None:
            return Offer()
        return offer(
            self._options,
            RunKind(self.kind),
            self._chosen,
            passes=int(self.passes),
            model=self.model,
        )

    @rx.event
    @is_authenticated
    async def open_dialog(self) -> EventSpec | None:
        """Open the dialog. With a version, the next step is to read with it."""
        try:
            options = await self._service.options(self.user_id, self.slug)
        except ProjectNotFoundError:
            return rx.toast.error(text("run.missing"))
        except Exception:
            logger.exception("Failed to open the dialog for a new run")
            return rx.toast.error(text("error.load"))
        self._options, self.error, self.passes = options, "", "1"
        self.kind = (RunKind.READ if options.version else RunKind.TYPES).value
        self._chosen = [source.id for source in options.sources]
        self.model = options.model
        self.is_open = True
        return None

    @rx.event
    def close(self) -> None:
        """Close the dialog."""
        self.is_open = False

    @rx.event
    def choose_kind(self, kind: str) -> None:
        """Choose what the run does."""
        self.kind = RunKind(kind).value

    @rx.event
    def choose_passes(self, passes: str) -> None:
        """Choose how often each passage is read."""
        self.passes = "2" if passes == "2" else "1"

    @rx.event
    def choose_model(self, model: str) -> None:
        """Choose the model that reads the documents."""
        self.model = model

    @rx.event
    def toggle(self, document_id: int) -> None:
        """Choose a document, or leave it out."""
        self._chosen = (
            [each for each in self._chosen if each != document_id]
            if document_id in self._chosen
            else [*self._chosen, document_id]
        )

    @rx.event
    def choose_all(self) -> None:
        """Choose all documents, or none if all are chosen."""
        if self._options:
            possible = readable(self._options, RunKind(self.kind))
            self._chosen = [] if self.offer.has_all else possible

    @rx.event
    @is_authenticated
    async def start(self, form: dict[str, Any]) -> EventSpec | None:
        """Start the run and show it."""
        chosen = [each.id for each in self.offer.documents if each.is_chosen]
        if not chosen:
            self.error = refusal_text(Refusal.NO_DOCUMENTS)
            return None
        new = NewRun(
            kind=RunKind(self.kind),
            documents=chosen,
            model=self.model,
            passes=int(self.passes) if self.kind == RunKind.READ else 1,
            goal=str(form.get("goal", "")).strip()[:LONGEST_GOAL],
        )
        self.error = await reason_of(self._service.start(self.user_id, self.slug, new))
        if self.error:
            return None
        self.is_open = False
        await self._load()
        return rx.redirect(page(f"/p/{self.slug}/runs"))
