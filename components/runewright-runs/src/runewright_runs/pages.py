"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable
from typing import Any

import reflex as rx
from appkit_user.authentication.templates import authenticated_page
from runewright_ui.language import text

from runewright_runs.components.runs_page import runs_page_content


def create_runs_page(
    frame: Callable[[rx.Component], rx.Component],
    *,
    on_load: Any,
    route: str = "/p/[project_slug]/runs",
) -> None:
    """Add the page with the last run, and the same page for a certain one.

    Args:
        frame: The frame of the app around the page. It has the dock and its dialogs.
        on_load: The events with which the frame reads its own data and the runs.
        route: The address of the page.
    """
    for address in (route, f"{route}/[run_number]"):
        authenticated_page(
            route=address,
            title=text("run.title"),
            template=frame,
            on_load=on_load,
        )(runs_page_content)
