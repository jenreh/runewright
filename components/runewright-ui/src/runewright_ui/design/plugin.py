"""What the design system adds to every page: the fonts and the light mode.

The browser of a customer must not contact another company when it opens a shared
link. The fonts are therefore npm packages and not links to a font service.
"""

from collections.abc import Sequence
from typing import Any, Final

import reflex as rx

_FONTS: Final[dict[str, str]] = {
    "@fontsource-variable/hanken-grotesk": "6.0.0",
    "@fontsource-variable/geist-mono": "6.0.0",
}


# Reflex saves the color mode in the browser. Another app on the same address can have
# saved the dark mode, and version 1 of the design system has no dark colors.
_LIGHT_MODE: Final = "try { localStorage.setItem('theme', 'light') } catch {}"


class DesignPlugin(rx.plugins.Plugin):
    """Add the fonts and the light mode to every page."""

    def get_frontend_dependencies(self, **_context: Any) -> tuple[str, ...]:
        """Return the npm packages with their fixed versions."""
        return tuple(f"{name}@{version}" for name, version in _FONTS.items())

    def get_stylesheet_paths(self, **_context: Any) -> Sequence[str]:
        """Return the style sheets that define the fonts."""
        return tuple(f"{name}/index.css" for name in _FONTS)

    def get_head_components(self, **_context: Any) -> Sequence[rx.Component]:
        """Return the script that runs before the page starts."""
        return [rx.el.script(_LIGHT_MODE)]
