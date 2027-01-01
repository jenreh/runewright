"""One document in the list."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_documents.components.document_menu import document_menu
from runewright_documents.components.viewer import page_map
from runewright_documents.state.edit_state import EditState
from runewright_documents.state.preview_state import PreviewState

_LEVELS: Final = ("check", "failed")


def _picture(color: rx.Var[str]) -> rx.Component:
    """A sheet of paper in the color of the type."""
    return rx.el.svg(
        rx.el.rect(
            x="0.5",
            y="0.5",
            width="33",
            height="43",
            rx="2.5",
            fill="var(--rw-surface)",
            stroke="var(--rw-line-strong)",
        ),
        rx.el.rect(x="5", y="6", width="24", height="17", fill=color, opacity="0.18"),
        rx.el.path(
            d="M5 29 H22 M5 33.5 H27 M5 38 H17",
            stroke=color,
            stroke_width="2",
            opacity="0.75",
        ),
        view_box="0 0 34 44",
        width="48",
        height="62",
        custom_attrs={"aria-hidden": True},
    )


def _state(row: Any) -> rx.Component:
    label = rx.el.span(row.state)
    return rx.match(
        row.level,
        *(
            (
                level,
                mn.badge(row.state, class_name="rw-document-mark", data_level=level),
            )
            for level in _LEVELS
        ),
        rx.cond(
            row.can_confirm,
            kit.quiet_button(
                text("documents.confirm"),
                on_click=EditState.ask_for_subject(row.id),
                size="sm",
            ),
            label,
        ),
    )


def document_row(row: Any) -> rx.Component:
    """A `Row` with the page map. The open document has a line in the accent color.

    A click anywhere in the row opens the document. For this, a layer lies above the
    texts and below the buttons, so the buttons need to know nothing about it.
    """
    is_open = row.id == PreviewState.document_id
    open_it = PreviewState.open_document(row.id, 1)
    button = rx.el.button(
        _picture(row.color),
        rx.el.span(
            rx.el.strong(row.name, class_name="rw-long-name"),
            rx.el.span(row.about),
            rx.el.span(row.found),
        ),
        type="button",
        on_click=open_it,
        class_name="rw-document-name",
        custom_attrs={"aria-pressed": is_open},
    )
    return rx.el.li(
        mn.box(
            on_click=open_it,
            class_name="rw-document-layer",
            custom_attrs={"aria-hidden": True},
        ),
        kit.long_name(button, row.name, class_name="rw-document-button"),
        mn.box(
            rx.cond(
                row.bars,
                page_map(
                    pages=row.pages,
                    bars=row.bars,
                    places=row.places,
                    width=row.width,
                    page=rx.cond(is_open, PreviewState.page, 0),
                    label=text("documents.map", name=row.name),
                    on_open=lambda page: PreviewState.open_document(row.id, page),
                ),
            ),
            class_name="rw-document-map",
        ),
        mn.box(_state(row), class_name="rw-document-state"),
        document_menu(row.id, row.name),
        key=row.id.to_string(),
        class_name="rw-document",
        custom_attrs={"data-open": is_open},
    )
