"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable

import reflex as rx
from appkit_apps import Page
from runewright_ui.language import text

from runewright_models import MODELS_PAGE
from runewright_models.components.models_page import models_page_content
from runewright_models.state.models_state import ModelsState


def create_models_page(frame: Callable[[rx.Component], rx.Component]) -> Page:
    """Return the page on which administrators set up the models.

    Args:
        frame: The frame of the app around the page.
    """
    return Page(
        route=MODELS_PAGE,
        title=text("models.page"),
        content=models_page_content,
        template=frame,
        admin_only=True,
        on_load=[ModelsState.load],
    )
