"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable
from functools import partial

import reflex as rx
from appkit_apps import Page
from runewright_ui.language import text

from runewright_projects.components.projects_page import (
    invite_button,
    projects_page_content,
)
from runewright_projects.state.projects_state import ProjectsState


def create_projects_page(frame: Callable[..., rx.Component]) -> Page:
    """Return the page with all projects of a person.

    Args:
        frame: The frame of the app around the page. ``right`` is its place for the
            button of the page.
    """
    return Page(
        route="/projects",
        title=text("projects.title"),
        content=projects_page_content,
        template=partial(frame, right=invite_button()),
        on_load=[ProjectsState.load_projects],
    )
