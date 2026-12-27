"""The Mantine theme, built from the tokens."""

from typing import Any, Final

import appkit_mantine as mn
from appkit_mantine.theme import ThemeDict

from runewright_ui.design.tokens import (
    COLORS,
    FONT_MONO,
    FONT_SIZES,
    FONT_TEXT,
    PALETTES,
    RADII,
    SHADOWS,
    SPACES,
)

_SIZES: Final = ("xs", "sm", "md", "lg", "xl")

_TEXT: Final = dict(
    zip(_SIZES, ("text-xs", "text-sm", "text-md", "text-lg", "title-sm"), strict=True)
)
"""Mantine has five text sizes. The larger titles are headings."""

_HEADINGS: Final = {
    "h1": "title-lg",
    "h2": "title-md",
    "h3": "title-sm",
    "h4": "text-lg",
    "h5": "text-md",
    "h6": "text-sm",
}

_SHADOWS: Final = dict(
    zip(_SIZES, ("raised", "raised", "float", "page", "dialog"), strict=True)
)

_COMPONENTS: Final[dict[str, Any]] = {
    "Button": {"defaultProps": {"size": "md"}},
    "ActionIcon": {
        "defaultProps": {"size": "md", "variant": "subtle", "color": "gray"}
    },
    "InputWrapper": {"defaultProps": {"size": "md"}},
    "Input": {"defaultProps": {"size": "md"}},
    "SegmentedControl": {"defaultProps": {"size": "sm"}},
    "Badge": {"defaultProps": {"radius": "sm", "variant": "default"}},
    "Modal": {
        "defaultProps": {
            "size": 740,
            "radius": "xl",
            "shadow": "xl",
            "padding": "xl",
            "centered": True,
        }
    },
    "Tooltip": {"defaultProps": {"radius": "sm", "openDelay": 300}},
    "Skeleton": {"defaultProps": {"radius": "sm"}},
}


def create_runewright_theme() -> ThemeDict:
    """Return the theme for Mantine."""
    return mn.create_theme(
        colors=PALETTES,
        primary_color="rune",
        primary_shade=6,
        white=COLORS["surface"],
        black=COLORS["ink"],
        font_family=FONT_TEXT,
        font_family_monospace=FONT_MONO,
        font_sizes={key: f"{FONT_SIZES[name].size}px" for key, name in _TEXT.items()},
        line_heights={key: f"{FONT_SIZES[name].line}px" for key, name in _TEXT.items()},
        headings={
            "fontFamily": FONT_TEXT,
            "fontWeight": "700",
            "sizes": {
                key: {
                    "fontSize": f"{FONT_SIZES[name].size}px",
                    "lineHeight": f"{FONT_SIZES[name].line}px",
                }
                for key, name in _HEADINGS.items()
            },
        },
        spacing={
            key: f"{space}px" for key, space in zip(_SIZES, SPACES[:5], strict=True)
        },
        radius={key: f"{radius}px" for key, radius in RADII.items()},
        default_radius="md",
        shadows={key: SHADOWS[name] for key, name in _SHADOWS.items()},
        cursor_type="pointer",
        respect_reduced_motion=True,
        components=_COMPONENTS,
    )


def set_runewright_theme() -> None:
    """Give the theme to the app. Call this before ``rx.App()`` is created."""
    mn.set_app_theme(create_runewright_theme())
