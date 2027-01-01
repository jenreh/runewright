"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable, Sequence
from typing import Any

import reflex as rx
from appkit_apps import Page
from runewright_ui.language import text

from runewright_documents.components.documents_page import documents_page_content
from runewright_documents.state.preview_state import PreviewState


def create_documents_page(
    frame: Callable[[rx.Component], rx.Component], *, on_load: Sequence[Any]
) -> Page:
    """Return the page with the documents of a project.

    Args:
        frame: The frame of the app around the page.
        on_load: The events with which the frame reads its own data.
    """
    return Page(
        route="/p/[project_slug]/documents",
        title=text("documents.title"),
        content=documents_page_content,
        template=frame,
        on_load=[*on_load, PreviewState.load_page],
    )
