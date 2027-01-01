"""The two places that take files: a button and an area to drop them."""

from collections.abc import Sequence
from typing import Any

import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_documents.backend.filetype import MEDIA_TYPES
from runewright_documents.state.upload_state import UploadState


def _accepted() -> dict[str, Sequence]:
    """Return the endings for each media type."""
    return {
        wanted: [ending for ending, type_ in MEDIA_TYPES.items() if type_ == wanted]
        for wanted in MEDIA_TYPES.values()
    }


def _takes_files(
    *children: Any, id_: str, max_bytes: int, **props: Any
) -> rx.Component:
    return rx.upload.root(
        *children,
        id=id_,
        accept=_accepted(),
        max_size=max_bytes,
        # The upload button is for the keyboard, so there is no second stop here.
        no_keyboard=True,
        on_drop=UploadState.receive(
            rx.upload_files_chunk(
                upload_id=id_, on_upload_progress=UploadState.show_progress
            )
        ),
        on_drop_rejected=UploadState.refuse,
        **props,
    )


def upload_button(max_bytes: int) -> rx.Component:
    """The main button of the page."""
    return _takes_files(
        kit.main_button(text("documents.upload"), px=17),
        id_="documents-button",
        max_bytes=max_bytes,
        no_drag=True,
    )


def drop_area(max_bytes: int) -> rx.Component:
    """The area below the list. It also says how far an upload is."""
    return _takes_files(
        rx.el.strong(
            rx.cond(
                UploadState.is_uploading,
                text("documents.uploading", percent=UploadState.percent),
                text("documents.drop"),
            ),
            custom_attrs={"aria-live": "polite"},
        ),
        rx.el.span(text("documents.drop_hint")),
        id_="documents-area",
        max_bytes=max_bytes,
        class_name="rw-drop",
        drag_active_style={
            "border-color": "var(--rw-accent)",
            "background-color": "var(--rw-accent-soft)",
        },
    )
