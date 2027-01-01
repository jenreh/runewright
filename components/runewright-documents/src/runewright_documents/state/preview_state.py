"""The document that is open beside the list."""

import logging
from collections.abc import AsyncGenerator
from typing import Any, Final

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from reflex.event import EventSpec
from runewright_projects import ProjectNotFoundError
from runewright_ui import addresses
from runewright_ui.texts import text

from runewright_documents.backend.models import (
    Document,
    DocumentNotFoundError,
    Record,
)
from runewright_documents.state.documents_state import DocumentsState

logger = logging.getLogger(__name__)

_ZOOM_STEP: Final = 25
_SMALLEST_ZOOM: Final = 50
_LARGEST_ZOOM: Final = 200


class PreviewState(DocumentsState):
    """One page of a document, as it looks and as it was read."""

    document_id: int = 0
    page: int = 1
    turns: int = 0
    """Changes if the preview has to go to ``page``. After scrolling it is there."""

    is_as_read: bool = False
    is_opening: bool = False
    """Whether another document was chosen and ``records`` are not there yet."""

    zoom: int = 100
    records: list[Record] = []

    @rx.var
    def name(self) -> str:
        """The name of the open document. It is empty if none is open."""
        return self._open.name if self._open else ""

    @rx.var
    def type(self) -> str:
        """The type of the open document."""
        return self._open.type if self._open else ""

    @rx.var
    def pages(self) -> int:
        """The number of pages of the open document."""
        return self._open.pages if self._open else 0

    @rx.var
    def is_unread(self) -> bool:
        """Whether nobody has read the open document yet."""
        return bool(self._open and self._open.is_open)

    @rx.var
    def section(self) -> str:
        """The heading of the open page, or what the document is about."""
        sections = [record.section for record in self.records if record.section]
        if sections:
            return sections[0].rpartition(" > ")[2]
        return self._open.subject if self._open else ""

    @rx.var
    def page_kinds(self) -> list[str]:
        """What is on each page of the open document, one letter for each record."""
        return self._open.page_kinds if self._open else []

    @rx.var
    def file_address(self) -> str:
        """Where the browser gets the file."""
        return addresses.file_route(
            f"/projects/{self.slug}/documents/{self.document_id}/file"
        )

    @rx.event
    @is_authenticated
    async def load_page(self) -> AsyncGenerator[Any]:
        """Show the documents, and open the one in the address."""
        try:
            await self._load()
            asked = self.router.url.query_parameters
            self._choose(_number(asked.get("doc")), _number(asked.get("page")))
            self.turns += 1
            await self._load_records()
        except Exception:
            logger.exception("Failed to load the documents")
            yield rx.toast.error(text("error.load"))
        finally:
            self.is_loading = self.is_opening = False
        if self.is_reading:
            yield PreviewState.read_waiting

    @rx.event
    @is_authenticated
    async def refresh(self) -> None:
        """Notice what others do. An open page sends this again and again."""
        try:
            await self._load()
            self._choose(self.document_id, self.page)
            await self._load_records()
        except Exception:
            # The next one follows soon, so there is no message for this one.
            logger.exception("Failed to refresh the documents")

    @rx.event(background=True)
    @is_authenticated
    async def read_waiting(self) -> AsyncGenerator[EventSpec]:
        """Read all documents that wait, one after the other."""
        try:
            while await self._service.read_next(self.user_id, self.slug):
                async with self:
                    await self._load()
                    self._choose(self.document_id, self.page)
                    await self._load_records()
        except ProjectNotFoundError:
            return
        except Exception:
            logger.exception("Failed to read the documents")
            yield rx.toast.error(text("error.load"))

    @rx.event
    @is_authenticated
    async def open_document(self, document_id: int, page: int) -> EventSpec:
        """Open a document. It gets its own address, so that "Back" works."""
        return await self._go(document_id, page)

    @rx.event
    @is_authenticated
    async def go_to(self, page: int) -> EventSpec:
        """Turn to a page of the open document."""
        return await self._go(self.document_id, page)

    @rx.event
    @is_authenticated
    async def scrolled_to(self, document_id: int, page: int) -> EventSpec | None:
        """Follow the reader, who scrolls through the pages of a document."""
        if document_id != self.document_id:
            return None
        self._choose(document_id, page)
        return await self._show_page()

    @rx.event
    @is_authenticated
    async def show_only_to_check(self, value: bool) -> EventSpec | None:
        """Show only what needs a check, and open the first of these documents."""
        self.is_only_to_check = value
        needy = [each for each in self._documents if each.needs_check]
        if not value or not needy or self._open in needy:
            return None
        return await self._go(needy[0].id, 1)

    @rx.event
    def show_view(self, view: str) -> None:
        """Show the page, or with ``read`` what the program has read there."""
        self.is_as_read = view == "read"

    @rx.event
    def zoom_in(self) -> None:
        """Make the page larger."""
        self.zoom = min(_LARGEST_ZOOM, self.zoom + _ZOOM_STEP)

    @rx.event
    def zoom_out(self) -> None:
        """Make the page smaller."""
        self.zoom = max(_SMALLEST_ZOOM, self.zoom - _ZOOM_STEP)

    @property
    def _open(self) -> Document | None:
        return self._find(self.document_id)

    @property
    def _address(self) -> str:
        return f"?doc={self.document_id}&page={self.page}"

    def _choose(self, document_id: int, page: int) -> None:
        """Open a document of the project, or the first one if it has no such one."""
        if document := self._find(document_id):
            self.document_id = document.id
            # Before a document is read, nobody knows how many pages it has.
            last = document.pages or (page if document.is_open else 1)
            self.page = max(1, min(last, page))
            return
        self.document_id = self._documents[0].id if self._documents else 0
        self.page = 1

    async def _load_records(self) -> None:
        self.records = []
        if self._open:
            try:
                self.records = await self._service.records(
                    self.user_id, self.slug, self.document_id, self.page
                )
            except ProjectNotFoundError, DocumentNotFoundError:
                logger.info("Document %d is gone", self.document_id)

    async def _go(self, document_id: int, page: int) -> EventSpec:
        is_open = document_id == self.document_id
        self._choose(document_id, page)
        self.turns += 1
        if is_open:
            return await self._show_page()
        self.records, self.is_opening = [], True
        return rx.redirect(addresses.page(f"/p/{self.slug}/documents") + self._address)

    async def _show_page(self) -> EventSpec:
        """Show another page of the open document."""
        await self._load_records()
        # A redirect would load the whole page again.
        return rx.call_script(
            f"history.replaceState(history.state, '', '{self._address}')"
        )


def _number(value: str | None) -> int:
    return int(value) if value and value.isdecimal() else 0
