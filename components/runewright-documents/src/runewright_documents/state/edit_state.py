"""What an editor does with a document: correct, read again and delete it."""

import logging
from collections.abc import Awaitable
from typing import Any

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from reflex.event import EventCallback, EventSpec
from runewright_projects import ProjectNotFoundError
from runewright_ui.addresses import page
from runewright_ui.texts import text

from runewright_documents.backend.models import DocumentNotFoundError
from runewright_documents.state.documents_state import DocumentsState
from runewright_documents.state.preview_state import PreviewState

logger = logging.getLogger(__name__)


class EditState(DocumentsState):
    """The dialog that is open, and the document that it is about."""

    dialog: str = ""
    """``subject`` or ``delete``."""

    edited: int = 0
    name: str = ""
    subject: str = ""
    warning: str = ""
    subject_error: str = ""

    @rx.event
    def ask_for_subject(self, document_id: int) -> None:
        """Open the dialog for the subject of a document."""
        self._show("subject", document_id)

    @rx.event
    def ask_to_delete(self, document_id: int) -> None:
        """Open the dialog that says what gets lost."""
        self._show("delete", document_id)

    @rx.event
    def close(self) -> None:
        """Close the dialog."""
        self.dialog = ""

    @rx.event
    @is_authenticated
    async def save_subject(self, form: dict[str, Any]) -> EventSpec | None:
        """Note what the document is about. A person has then confirmed it."""
        subject = str(form.get("subject", "")).strip()
        if not subject:
            self.subject_error = text("documents.subject_missing")
            return None
        error = await self._try(
            self._service.set_subject(self.user_id, self.slug, self.edited, subject)
        )
        return rx.toast.error(error) if error else None

    @rx.event
    @is_authenticated
    async def delete(self) -> list[EventSpec]:
        """Delete the document, its file and everything that was found in it."""
        error = await self._try(
            self._service.delete(self.user_id, self.slug, self.edited)
        )
        if error:
            return [rx.toast.error(error)]
        return [
            rx.toast.success(text("documents.deleted", name=self.name)),
            rx.redirect(page(f"/p/{self.slug}/documents")),
        ]

    @rx.event
    @is_authenticated
    async def read_again(self, document_id: int) -> EventSpec | EventCallback:
        """Read a document once more, e.g., because the program finds more now."""
        error = await self._try(
            self._service.read_again(self.user_id, self.slug, document_id)
        )
        return rx.toast.error(error) if error else PreviewState.read_waiting

    def _show(self, dialog: str, document_id: int) -> None:
        if document := self._find(document_id):
            self.dialog, self.edited = dialog, document_id
            self.name, self.subject = document.name, document.subject
            self.subject_error = ""
            count = sum(map(len, document.page_kinds))
            key = "one" if count == 1 else "many"
            self.warning = text(f"documents.delete_hint.{key}", count=count)

    async def _try(self, action: Awaitable[object]) -> str:
        """Change the document. Return why it failed, or nothing."""
        try:
            await action
            self.dialog = ""
            await self._load()
        except ProjectNotFoundError, DocumentNotFoundError:
            return text("documents.not_found")
        except Exception:
            logger.exception("Failed to change a document")
            return text("error.save")
        return ""
