"""The documents of the open project."""

import re
from typing import Final

import reflex as rx
from appkit_commons.registry import service_registry
from appkit_user.authentication.states import UserSession
from runewright_projects import ProjectNotFoundError
from runewright_ui.addresses import place

from runewright_documents.backend.models import Document
from runewright_documents.backend.overview import Row, rows, summary
from runewright_documents.backend.services import DocumentService

_PART: Final = 100
"""A long list comes in parts of this size."""


class DocumentsState(UserSession):
    """The list of the documents."""

    slug: str = ""
    """The address of the project that the list belongs to."""

    is_loading: bool = True
    can_edit: bool = False
    """This only hides buttons. The service checks the role again."""

    max_bytes: int = 0
    """The browser does not send larger files."""

    is_only_to_check: bool = False
    shown: int = _PART

    # They stay on the server, because the browser only needs the rows.
    _documents: list[Document] = []

    @rx.var
    def rows(self) -> list[Row]:
        """The documents that the list shows."""
        chosen = [
            row
            for row, document in zip(
                rows(self._documents, can_edit=self.can_edit),
                self._documents,
                strict=True,
            )
            if document.needs_check or not self.is_only_to_check
        ]
        return chosen[: self.shown]

    @rx.var
    def summary(self) -> str:
        """The number of documents and pages."""
        return summary(self._documents)

    @rx.var
    def count(self) -> int:
        """The number of documents."""
        return len(self._documents)

    @rx.var
    def count_to_check(self) -> int:
        """The number of documents that a person should look at."""
        return sum(document.needs_check for document in self._documents)

    @rx.var
    def has_more(self) -> bool:
        """Whether the list is longer than what is shown."""
        chosen = self.count_to_check if self.is_only_to_check else self.count
        return chosen > self.shown

    @rx.var
    def is_reading(self) -> bool:
        """Whether a document still has to be read."""
        return any(document.is_open for document in self._documents)

    @rx.event
    def show_more(self) -> None:
        """Show the next part of the list."""
        self.shown += _PART

    @property
    def _service(self) -> DocumentService:
        return service_registry().get(DocumentService)

    def _find(self, document_id: int) -> Document | None:
        return next((d for d in self._documents if d.id == document_id), None)

    async def _load(self) -> None:
        """Read the documents of the project in the address."""
        found = re.match(r"/p/([^/]+)/", place(self.router.url.path))
        self.slug = found[1] if found else ""
        self.max_bytes = self._service.max_bytes
        try:
            self._documents = await self._service.all(self.user_id, self.slug)
            self.can_edit = await self._service.may_edit(self.user_id, self.slug)
        except ProjectNotFoundError:
            # The frame says that the person cannot see this project.
            self._documents, self.can_edit = [], False
