"""What the design system adds to every page: tokens and fonts.

The browser of a customer must not contact another company when it opens a shared
link. The fonts are therefore npm packages and not links to a font service.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import reflex as rx

from runewright_ui.design.tokens import css_variables, dark_css_variables

_FONTS: Final[dict[str, str]] = {
    "@fontsource-variable/hanken-grotesk": "6.0.0",
    "@fontsource-variable/geist-mono": "6.0.0",
}


_TOKENS_CSS: Final = "runewright-tokens.css"


def _rule(selector: str, variables: dict[str, str]) -> str:
    lines = [f"    {name}: {value};" for name, value in variables.items()]
    return "\n".join([f"{selector} {{", *lines, "}", ""])


def _tokens_css() -> str:
    # Reflex puts the class "dark" on the page in dark mode.
    return _rule(":root", css_variables()) + _rule(".dark", dark_css_variables())


class DesignPlugin(rx.plugins.Plugin):
    """Add the tokens and the fonts to every page."""

    def get_frontend_dependencies(self, **_context: Any) -> tuple[str, ...]:
        """Return the npm packages with their fixed versions."""
        return tuple(f"{name}@{version}" for name, version in _FONTS.items())

    def get_static_assets(self, **_context: Any) -> Sequence[tuple[Path, str]]:
        """Return the tokens as a style sheet. Reflex writes it at each build."""
        return ((Path("styles") / _TOKENS_CSS, _tokens_css()),)

    def get_stylesheet_paths(self, **_context: Any) -> Sequence[str]:
        """Return the style sheets for the tokens and the fonts."""
        fonts = (f"{name}/index.css" for name in _FONTS)
        return (f"./{_TOKENS_CSS}", *fonts)
