"""What every page needs around it: the theme and the fonts.

The browser of a customer must not contact another company when it opens a shared
link. The fonts are therefore npm packages and not links to a font service.
"""

from typing import Final

import appkit_mantine as mn
import reflex as rx
from reflex.utils.imports import ImportDict

from runewright_ui.design.theme import create_runewright_theme

FONTS: Final[dict[str, str]] = {
    "@fontsource-variable/hanken-grotesk": "6.0.0",
    "@fontsource-variable/geist-mono": "6.0.0",
}


class _Fonts(rx.Fragment):
    lib_dependencies: list[str] = [
        f"{name}@{version}" for name, version in FONTS.items()
    ]

    def add_imports(self) -> ImportDict:
        return {"": [f"{name}/index.css" for name in FONTS]}


def with_design(content: rx.Component | str) -> rx.Component:
    """Show the page in the design of Runewright. Other apps keep theirs."""
    return mn.mantine_provider(
        _Fonts.create(), content, theme=create_runewright_theme()
    )
