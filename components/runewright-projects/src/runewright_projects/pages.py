"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable
from functools import partial

import reflex as rx
from appkit_user.authentication.templates import authenticated_page
from runewright_ui.language import text

from runewright_projects.components.projects_page import (
    invite_button,
    projects_page_content,
)
from runewright_projects.state.projects_state import ProjectsState


def create_projects_page(
    frame: Callable[..., rx.Component], route: str = "/projects"
) -> Callable:
    """Add the page with all projects of a person.

    Args:
        frame: The frame of the app around the page. ``right`` is its place for the
            button of the page.
        route: The address of the page.
    """

    @authenticated_page(
        route=route,
        title=text("projects.title"),
        template=partial(frame, right=invite_button()),
        on_load=ProjectsState.load_projects,
    )
    def projects_page() -> rx.Component:
        return projects_page_content()

    return projects_page
