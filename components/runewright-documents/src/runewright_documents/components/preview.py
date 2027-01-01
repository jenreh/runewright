"""The open document: one page as it looks, and what the program has read there."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_documents.components.document_menu import document_menu
from runewright_documents.components.viewer import file_preview, page_strip
from runewright_documents.state.preview_state import PreviewState

_KINDS: Final = (
    "table",
    "parts_list",
    "room_label",
    "title_block",
    "figure",
    "prose",
    "column",
    "note",
)
_PAGE: Final = "page"
_READ: Final = "read"

# Icons of the boards, on a grid of 16 x 16
_LEFT: Final = "M10 3 5 8 10 13"
_RIGHT: Final = "M6 3 11 8 6 13"
_MINUS: Final = "M3 8H13"
_PLUS: Final = "M3 8H13M8 3V13"


# ── Header ───────────────────────────────────────────────────────────────


def _header() -> rx.Component:
    return mn.box(
        mn.box(
            kit.long_name(
                rx.el.h2(PreviewState.name, class_name="rw-long-name"),
                PreviewState.name,
            ),
            rx.el.div(PreviewState.section),
            class_name="rw-preview-title",
        ),
        document_menu(PreviewState.document_id, PreviewState.name),
        mn.segmented_control(
            data=[
                {"value": _PAGE, "label": text("preview.page")},
                {"value": _READ, "label": text("preview.read")},
            ],
            value=rx.cond(PreviewState.is_as_read, _READ, _PAGE),
            on_change=PreviewState.show_view,
            custom_attrs={"aria-label": text("preview.view")},
        ),
        class_name="rw-preview-header",
    )


# ── Pages and zoom ───────────────────────────────────────────────────────


def _control(label: str, icon: str, on_click: Any) -> rx.Component:
    return rx.el.button(
        rx.el.svg(
            rx.el.path(d=icon),
            view_box="0 0 16 16",
            width="16",
            height="16",
            custom_attrs={"aria-hidden": True},
        ),
        type="button",
        on_click=on_click,
        custom_attrs={"aria-label": label},
    )


def _controls() -> rx.Component:
    turn = PreviewState.go_to
    return mn.box(
        rx.cond(
            PreviewState.pages > 1,
            rx.fragment(
                _control(text("preview.previous"), _LEFT, turn(PreviewState.page - 1)),
                rx.el.span(
                    text(
                        "preview.of", page=PreviewState.page, pages=PreviewState.pages
                    ),
                    class_name="rw-preview-page",
                ),
                _control(text("preview.next"), _RIGHT, turn(PreviewState.page + 1)),
                rx.el.i(),
            ),
        ),
        _control(text("preview.zoom_out"), _MINUS, PreviewState.zoom_out),
        rx.el.span(PreviewState.zoom, "%", class_name="rw-preview-zoom"),
        _control(text("preview.zoom_in"), _PLUS, PreviewState.zoom_in),
        class_name="rw-preview-controls",
        custom_attrs={"role": "group", "aria-label": text("preview.controls")},
    )


# ── As read ──────────────────────────────────────────────────────────────


def _box(box: Any) -> rx.Component:
    """The place on the page, if the reader knows it."""
    return rx.el.code(
        rx.cond(
            box,
            text("preview.box", box=box.join(", ")),
            text("preview.no_box"),
        )
    )


def _record(record: Any) -> rx.Component:
    """A `Record` as text. The text of a document is never HTML of this page."""
    kind = rx.match(
        record.kind, *((each, text(f"preview.kind.{each}")) for each in _KINDS), ""
    )
    return rx.el.article(
        rx.el.header(rx.el.strong(kind), rx.el.span(record.section), _box(record.box)),
        rx.cond(record.text, rx.el.pre(record.text)),
    )


def _as_read() -> rx.Component:
    nothing = rx.cond(
        PreviewState.is_opening,
        kit.loading_lines(6),
        rx.el.p(
            rx.cond(
                PreviewState.is_unread,
                text("preview.not_read_yet"),
                text("preview.nothing_read"),
            ),
            class_name="rw-preview-note",
        ),
    )
    return mn.box(
        rx.cond(
            PreviewState.records,
            rx.foreach(PreviewState.records, _record),
            nothing,
        ),
        class_name="rw-as-read",
        style={"zoom": PreviewState.zoom / 100},
    )


# ── All parts ────────────────────────────────────────────────────────────


def _open_document() -> rx.Component:
    return rx.fragment(
        _header(),
        mn.box(
            rx.cond(
                PreviewState.pages > 1,
                page_strip(
                    kinds=PreviewState.page_kinds,
                    document=PreviewState.document_id,
                    page=PreviewState.page,
                    label=text("preview.pages"),
                    page_label=text("preview.page_number", number="{number}"),
                    on_open=PreviewState.go_to,
                ),
            ),
            mn.box(
                rx.cond(
                    PreviewState.is_as_read,
                    _as_read(),
                    file_preview(
                        address=PreviewState.file_address,
                        type=PreviewState.type,
                        name=PreviewState.name,
                        page=PreviewState.page,
                        turns=PreviewState.turns,
                        zoom=PreviewState.zoom,
                        is_dark=rx.color_mode == "dark",
                        lines=kit.loading_page(),
                        opening=text("preview.opening"),
                        failed=text("preview.failed"),
                        on_scroll_to=PreviewState.scrolled_to(PreviewState.document_id),
                    ),
                ),
                class_name="rw-preview-content",
            ),
            _controls(),
            class_name="rw-preview-body",
        ),
    )


def _waiting_page() -> rx.Component:
    """Nobody knows yet whether the project has a document."""
    return mn.box(
        mn.box(
            mn.box(kit.loading_page(), class_name="rw-paper-lines"),
            class_name="rw-paper rw-paper-page",
        ),
        class_name="rw-preview-content",
    )


def preview() -> rx.Component:
    """The right side of the page."""
    return rx.el.section(
        rx.cond(
            PreviewState.document_id > 0,
            _open_document(),
            rx.cond(
                PreviewState.is_loading,
                _waiting_page(),
                kit.empty_view(text("preview.none"), "", icon="file_text"),
            ),
        ),
        class_name="rw-preview",
        custom_attrs={"aria-label": text("preview.title")},
    )
