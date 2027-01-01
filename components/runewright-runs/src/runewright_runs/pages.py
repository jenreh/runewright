"""The page of this package. The app gives it the frame and adds it."""

from collections.abc import Callable, Sequence
from typing import Any, Final

import reflex as rx
from appkit_apps import Page
from runewright_ui.language import text

from runewright_runs.components.runs_page import runs_page_content

_ROUTE: Final = "/p/[project_slug]/runs"


def create_runs_pages(
    frame: Callable[[rx.Component], rx.Component], *, on_load: Sequence[Any]
) -> list[Page]:
    """Return the page with the last run, and the same page for a certain one.

    Args:
        frame: The frame of the app around the page. It has the dock and its dialogs.
        on_load: The events with which the frame reads its own data and the runs.
    """
    return [
        Page(
            route=route,
            title=text("run.title"),
            content=runs_page_content,
            template=frame,
            on_load=on_load,
        )
        for route in (_ROUTE, f"{_ROUTE}/[run_number]")
    ]
