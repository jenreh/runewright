"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable
from typing import Any

import reflex as rx
from appkit_user.authentication.templates import authenticated_page
from runewright_ui.texts import text

from runewright_documents.components.documents_page import documents_page_content
from runewright_documents.state.preview_state import PreviewState


def create_documents_page(
    frame: Callable[[rx.Component], rx.Component],
    *,
    on_load: Any,
    max_bytes: int,
    route: str = "/p/[project_slug]/documents",
) -> Callable:
    """Add the page with the documents of a project.

    Args:
        frame: The frame of the app around the page.
        on_load: The events with which the frame reads its own data.
        max_bytes: The size of the largest file that a person can upload.
        route: The address of the page.
    """

    @authenticated_page(
        route=route,
        title=text("documents.title"),
        template=frame,
        # ty takes the event for a plain method.
        on_load=[*on_load, PreviewState.load_page],  # ty: ignore[invalid-argument-type]
    )
    def documents_page() -> rx.Component:
        return documents_page_content(max_bytes)

    # ty sees the page, but the decorator returns the function that builds it.
    return documents_page  # ty: ignore[invalid-explicit-return]
