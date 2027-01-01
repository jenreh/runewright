"""The page Models. Only administrators can use its events."""

import logging
import os
from collections.abc import Awaitable
from typing import Any

import reflex as rx
from appkit_commons.registry import service_registry
from appkit_user.authentication.access import admin_state
from appkit_user.authentication.decorators import requires_admin
from appkit_user.authentication.states import UserSession
from reflex.event import EventSpec
from runewright_ui.texts import text

from runewright_models.backend.form import (
    Draft,
    Service,
    draft_of,
    problem_text,
    read_form,
    service_of,
)
from runewright_models.backend.models import LanguageModel, ModelRefusedError
from runewright_models.backend.services import ModelService
from runewright_models.backend.view import Row, rows

logger = logging.getLogger(__name__)


@admin_state
class ModelsState(UserSession):
    """All models, and the dialog for one of them."""

    is_loading: bool = True
    query: str = ""

    is_open: bool = False
    form_version: int = 0
    """A new version fills the form with another draft."""

    draft: Draft = Draft()
    provider: str = Draft().provider
    errors: dict[str, str] = {}
    installed: list[str] = []
    """The models of an own Ollama server."""

    _models: list[LanguageModel] = []
    _edited: int | None = None

    @rx.var
    def rows(self) -> list[Row]:
        """The models that fit the filter."""
        return rows(self._models, self.query, os.environ)

    @rx.var
    def has_models(self) -> bool:
        """Whether there is any model."""
        return bool(self._models)

    @rx.var
    def is_new(self) -> bool:
        """Whether the dialog adds a model."""
        return self._edited is None

    @rx.var
    def service(self) -> Service:
        """What the chosen service needs."""
        return service_of(self.provider)

    # ── The view ────────────────────────────────────────────────────────

    @rx.event
    def search(self, query: str) -> None:
        """Show only the models with this in one of their names."""
        self.query = query

    @rx.event
    def add(self) -> None:
        """Open the dialog for a new model."""
        self._open(Draft(), None)

    @rx.event
    def edit(self, model_id: int) -> EventSpec | None:
        """Open the dialog for a model."""
        for model in self._models:
            if model.id == model_id:
                self._open(draft_of(model), model_id)
        return self._ask_for_installed(self.draft.address)

    @rx.event
    def close(self) -> None:
        """Close the dialog."""
        self.is_open = False

    @rx.event
    def choose_provider(self, provider: str) -> EventSpec | None:
        """Show the fields that this service needs."""
        self.provider = Draft(provider=provider).provider
        self.errors, self.installed = {}, []
        return self._ask_for_installed(self.service.address)

    # ── The models ──────────────────────────────────────────────────────

    @rx.event
    @requires_admin
    async def load(self) -> EventSpec | None:
        """Show all models."""
        try:
            self._models = await self._service.all()
        except Exception:
            logger.exception("Failed to load the models")
            return rx.toast.error(text("error.load"))
        finally:
            self.is_loading = False
        return None

    @rx.event
    @requires_admin
    async def look_for_installed(self, address: str) -> None:
        """Offer the models that an own Ollama server has."""
        if self.provider == "ollama":
            self.installed = await self._service.installed(address)

    @rx.event
    @requires_admin
    async def save(self, form: dict[str, Any]) -> EventSpec | None:
        """Add the model, or change the one that is open."""
        self.errors = {}
        try:
            await self._service.save(read_form(form), self._edited)
        except ModelRefusedError as refused:
            self.errors = {
                # The sentence about a missing price stands at the first of both.
                "input_price" if field == "price" else field: problem_text(
                    problem, self.provider
                )
                for field, problem in refused.problems.items()
            }
            return None
        except Exception as error:  # noqa: BLE001
            # The message of an error could quote the key.
            logger.error("Failed to save a model: %s", type(error).__name__)  # noqa: TRY400
            return rx.toast.error(text("error.save"))
        self.is_open = False
        return await self._reload()

    @rx.event
    @requires_admin
    async def switch(self, model_id: int, is_active: bool) -> EventSpec | None:  # noqa: FBT001
        """Offer a model for new runs, or stop offering it."""
        return await self._change(self._service.switch(model_id, is_active=is_active))

    @rx.event
    @requires_admin
    async def remove(self, model_id: int) -> EventSpec | None:
        """Delete a model and its key."""
        return await self._change(self._service.delete(model_id))

    @property
    def _service(self) -> ModelService:
        return service_registry().get(ModelService)

    def _open(self, draft: Draft, model_id: int | None) -> None:
        self.draft, self.provider, self._edited = draft, draft.provider, model_id
        self.errors, self.installed = {}, []
        self.form_version += 1
        self.is_open = True

    def _ask_for_installed(self, address: str) -> EventSpec | None:
        """The answer of the server can take a moment, so the dialog opens first."""
        if self.provider != "ollama":
            return None
        return ModelsState.look_for_installed(address)

    async def _change(self, action: Awaitable[None]) -> EventSpec | None:
        try:
            await action
        except Exception:
            logger.exception("Failed to change a model")
            return rx.toast.error(text("error.save"))
        return await self._reload()

    async def _reload(self) -> EventSpec | None:
        try:
            self._models = await self._service.all()
        except Exception:
            logger.exception("Failed to load the models")
            return rx.toast.error(text("error.load"))
        return None
