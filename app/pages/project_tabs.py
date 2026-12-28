"""The pages of a project that a later version adds."""

from functools import partial
from typing import Final

from appkit_user.authentication.templates import authenticated_page
from runewright_ui.texts import text

from app.components.frame import project_frame, unbuilt_view
from app.navigation import Tab
from app.states.frame_state import FrameState

_BUILT: Final = {Tab.DOCUMENTS}
"""These pages come from a package of their own."""


def add_unbuilt_pages() -> None:
    """Add a page for each tab that has no package yet."""
    for tab in set(Tab) - _BUILT:
        authenticated_page(
            route=f"/p/[project_slug]/{tab}",
            title=text(f"tab.{tab}"),
            template=project_frame(tab),
            # ty takes the event for a plain method.
            on_load=FrameState.refresh,  # ty: ignore[invalid-argument-type]
        )(partial(unbuilt_view, tab))
