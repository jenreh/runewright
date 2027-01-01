"""The layouts of the pages that belong to the server, if Runewright runs alone."""

from collections.abc import Callable
from typing import Final

import reflex as rx
from runewright_ui.design.provider import with_design

_CLASS: Final = "app-runewright"
"""The server gives this class to the pages of Runewright, and the style sheet needs it."""


def account_page(
    frame: Callable[[rx.Component], rx.Component],
) -> Callable[[rx.Component], rx.Component]:
    """Return the layout for the profile and the user management."""
    return lambda content: rx.el.div(frame(content), class_name=_CLASS)


def public_page(content: rx.Component) -> rx.Component:
    """Layout for pages without a session, such as the login."""
    return rx.el.div(with_design(content), class_name=_CLASS)
