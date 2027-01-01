"""The pages of a project that a later version adds."""

from functools import partial
from typing import Final

from appkit_user.authentication.templates import authenticated_page
from runewright_ui.language import text

from app.components.frame import LOADS, project_frame, unbuilt_view
from app.navigation import Tab

_BUILT: Final = {Tab.DOCUMENTS, Tab.RUNS}
"""These pages come from a package of their own."""


def add_unbuilt_pages() -> None:
    """Add a page for each tab that has no package yet."""
    for tab in set(Tab) - _BUILT:
        authenticated_page(
            route=f"/p/[project_slug]/{tab}",
            title=text(f"tab.{tab}"),
            template=project_frame(tab),
            on_load=LOADS,
        )(partial(unbuilt_view, tab))
