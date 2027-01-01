"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable

import reflex as rx
from appkit_user.authentication.templates import authenticated_page
from runewright_ui.language import text

from runewright_models import MODELS_PAGE
from runewright_models.components.models_page import models_page_content
from runewright_models.state.models_state import ModelsState


def create_models_page(frame: Callable[..., rx.Component]) -> Callable:
    """Add the page on which administrators set up the models.

    Args:
        frame: The frame of the app around the page.
    """

    @authenticated_page(
        route=MODELS_PAGE,
        title=text("models.page"),
        template=frame,
        admin_only=True,
        on_load=ModelsState.load,
    )
    def models_page() -> rx.Component:
        return models_page_content()

    return models_page
