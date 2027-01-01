"""The page Documents, see section 4.2 of the UI spec."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text
from runewright_ui.timer import timer

from runewright_documents.components.dialogs import delete_dialog, subject_dialog
from runewright_documents.components.document_row import document_row
from runewright_documents.components.preview import preview
from runewright_documents.components.upload import drop_area, upload_button
from runewright_documents.state.documents_state import DocumentsState
from runewright_documents.state.preview_state import PreviewState

# A variable of the browser here, which the type checker cannot see
_ROWS: Final[Any] = DocumentsState.rows

_REFRESH_SECONDS: Final = 20
_READING_SECONDS: Final = 3


def _filter(label: str | rx.Var[str], *, only_to_check: bool) -> rx.Component:
    is_chosen = DocumentsState.is_only_to_check == only_to_check
    return kit.second_button(
        label,
        on_click=PreviewState.show_only_to_check(only_to_check),
        custom_attrs={"aria-pressed": is_chosen},
    )


def _head(max_bytes: int) -> rx.Component:
    return mn.box(
        mn.box(
            mn.title(text("documents.title"), order=1),
            rx.el.p(DocumentsState.summary),
        ),
        _filter(text("documents.all", count=DocumentsState.count), only_to_check=False),
        _filter(
            text("documents.to_check", count=DocumentsState.count_to_check),
            only_to_check=True,
        ),
        rx.cond(DocumentsState.can_edit, upload_button(max_bytes)),
        class_name="rw-documents-head",
    )


def _nothing() -> rx.Component:
    return rx.cond(
        DocumentsState.is_only_to_check,
        kit.empty_view(
            text("documents.none_to_check"),
            text("documents.none_to_check_hint"),
            icon="circle_check",
        ),
        kit.empty_view(
            text("documents.none_title"), text("documents.none_hint"), icon="files"
        ),
    )


def _list() -> rx.Component:
    return rx.cond(
        _ROWS,
        rx.fragment(
            rx.el.ul(rx.foreach(_ROWS, document_row), class_name="rw-document-list"),
            rx.cond(
                DocumentsState.has_more,
                kit.second_button(
                    text("documents.more"), on_click=DocumentsState.show_more
                ),
            ),
        ),
        _nothing(),
    )


def documents_page_content(max_bytes: int) -> rx.Component:
    """All documents of a project, and beside them the one that is open.

    Args:
        max_bytes: The browser does not send larger files.
    """
    return mn.box(
        rx.el.section(
            _head(max_bytes),
            rx.cond(DocumentsState.is_loading, kit.loading_lines(4), _list()),
            rx.cond(DocumentsState.can_edit, drop_area(max_bytes)),
            custom_attrs={"aria-label": text("documents.title")},
        ),
        preview(),
        subject_dialog(),
        delete_dialog(),
        timer(
            seconds=rx.cond(
                DocumentsState.is_reading, _READING_SECONDS, _REFRESH_SECONDS
            ),
            on_tick=PreviewState.refresh,
        ),
        class_name="rw-documents",
    )
