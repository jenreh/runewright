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
    SHADOWS,
    SPACES,
)

_SIZES: Final = ("xs", "sm", "md", "lg", "xl")

_TEXT: Final = dict(
    zip(_SIZES, ("text-12", "text-13", "text-14", "text-15", "text-18"), strict=True)
)
"""Mantine has five text sizes. The larger titles are headings."""

_HEADINGS: Final = {
    "h1": "title-30",
    "h2": "title-18",
    "h3": "title-16",
    "h4": "title-15",
    "h5": "text-14",
    "h6": "text-13",
}

_RADII: Final = dict(zip(_SIZES, (4, 8, 10, 14, 18), strict=True))

_SHADOWS: Final = dict(
    zip(_SIZES, ("raised", "raised", "float", "page", "dialog"), strict=True)
)

_COMPONENTS: Final[dict[str, Any]] = {
    "Button": {"defaultProps": {"size": "md"}},
    "ActionIcon": {
        "defaultProps": {"size": "md", "variant": "subtle", "color": "gray"}
    },
    # The size sets the height and the text: "lg" has 46 and 15 px, "sm" 40 and 13 px.
    "InputWrapper": {"defaultProps": {"size": "lg"}},
    "Input": {"defaultProps": {"size": "lg"}},
    "SegmentedControl": {"defaultProps": {"size": "sm"}},
    "Switch": {"defaultProps": {"size": "lg", "withThumbIndicator": False}},
    "Badge": {"defaultProps": {"radius": "sm", "variant": "default"}},
    "Modal": {
        "defaultProps": {
            "size": 740,
            "radius": "xl",
            "shadow": "xl",
            "yOffset": 86,
            "overlayProps": {"color": COLORS["ink"], "backgroundOpacity": 0.5},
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
        radius={key: f"{radius}px" for key, radius in _RADII.items()},
        default_radius="md",
        shadows={key: SHADOWS[name] for key, name in _SHADOWS.items()},
        font_smoothing=False,
        cursor_type="pointer",
        respect_reduced_motion=True,
        components=_COMPONENTS,
    )


def set_runewright_theme() -> None:
    """Give the theme to the app. Call this before ``rx.App()`` is created."""
    mn.set_app_theme(create_runewright_theme())
