"""All values of the design system. No other file may contain a color or a size.

The style sheet gets these values as CSS variables, see ``stylesheet.py``. Mantine
gets them through the theme, see ``theme.py``. The graph gets the color values
directly, because Cytoscape paints on a canvas and cannot read CSS variables.
"""

from typing import Final, NamedTuple

PALETTES: Final[dict[str, list[str]]] = {
    "rune": [
        "#F3F9F7",
        "#E1F0EB",
        "#CFE7DF",
        "#A9CFC3",
        "#6FA494",
        "#2E806D",
        "#0B6B58",
        "#084F41",
        "#063D32",
        "#042B23",
    ],
    "gray": [
        "#F7F9F8",
        "#F2F4F3",
        "#E4E9E6",
        "#DCE2DF",
        "#C1CBC6",
        "#7C8F87",
        "#52615B",
        "#3E4C46",
        "#26332E",
        "#12201C",
    ],
    "ochre": [
        "#FDF7EA",
        "#FBEBCB",
        "#F6D79A",
        "#F0B65A",
        "#D9932B",
        "#A86A0C",
        "#8A5200",
        "#744400",
        "#573300",
        "#3B2200",
    ],
    "red": [
        "#F8F0EE",
        "#F1DAD5",
        "#E3B5AC",
        "#D18D80",
        "#BD6455",
        "#B04F3D",
        "#A5402E",
        "#852F20",
        "#642318",
        "#45180F",
    ],
}
"""Ten shades of each color, from light to dark, because Mantine needs exactly ten."""

_RUNE, _GRAY, _OCHRE, _RED = PALETTES.values()

COLORS: Final[dict[str, str]] = {
    "ground": _GRAY[1],
    "surface": "#FFFFFF",
    "row-hover": "#EEF3F1",
    "line": _GRAY[3],
    "line-strong": _GRAY[4],
    "line-control": _GRAY[5],
    "ink": _GRAY[9],
    "ink-muted": _GRAY[6],
    "ink-faint": "#5D6D66",
    "accent": _RUNE[6],
    "accent-dark": _RUNE[7],
    "accent-soft": _RUNE[1],
    "accent-line": _RUNE[3],
    "wait": _OCHRE[6],
    "wait-dark": _OCHRE[7],
    "wait-soft": _OCHRE[1],
    "danger": _RED[6],
    "danger-soft": _RED[0],
    "dock-accent": "#6FD6BC",
    "dock-wait": _OCHRE[3],
    "dock-muted": "#A9B9B3",
    "dock-line": "#657A71",
    "dock-track": "#33463F",
}
"""Colors by their use. A name never says which color it is."""


class Kind(NamedTuple):
    """Color of a top level type: for its line and icon, and for its fill."""

    line: str
    fill: str


KINDS: Final[tuple[Kind, ...]] = (
    Kind("#4B4A94", "#F1F1F6"),
    Kind("#2D5B92", "#EEF2F6"),
    Kind("#17697B", "#ECF3F4"),
    Kind("#5A6A1E", "#F2F3ED"),
    Kind("#95590A", "#F7F2EB"),
    Kind("#A5402E", "#F8F0EE"),
    Kind("#97395F", "#F7EFF2"),
    Kind("#774089", "#F4F0F6"),
)
"""``kind-1`` to ``kind-8``. Green is missing, because it always means "selected"."""


class FontSize(NamedTuple):
    """Size and line height in px, and the weight."""

    size: int
    line: int
    weight: int


FONT_SIZES: Final[dict[str, FontSize]] = {
    "text-xs": FontSize(12, 16, 500),
    "text-sm": FontSize(13, 18, 400),
    "text-md": FontSize(14, 20, 400),
    "text-lg": FontSize(15, 22, 400),
    "title-sm": FontSize(17, 24, 700),
    "title-md": FontSize(20, 26, 700),
    "title-lg": FontSize(26, 32, 700),
    "title-xl": FontSize(34, 40, 700),
}

FONT_TEXT: Final = "'Hanken Grotesk Variable', 'Helvetica Neue', Arial, sans-serif"
FONT_MONO: Final = "'Geist Mono Variable', ui-monospace, Menlo, monospace"

SPACES: Final[tuple[int, ...]] = (4, 8, 12, 16, 24, 32)

CONTROLS: Final[dict[str, int]] = {"control-md": 44, "control-sm": 36, "chip": 26}
"""Heights in px."""

RADII: Final[dict[str, int]] = {"xs": 4, "sm": 8, "md": 10, "lg": 14, "xl": 18}

SHADOWS: Final[dict[str, str]] = {
    "raised": "0 2px 8px rgba(18, 32, 28, 0.06)",
    "page": "0 1px 2px rgba(18, 32, 28, 0.12), 0 10px 30px rgba(18, 32, 28, 0.08)",
    "float": "0 12px 34px rgba(18, 32, 28, 0.09)",
    "dialog": "0 30px 80px rgba(18, 32, 28, 0.35)",
}

MOVES: Final[dict[str, str]] = {
    "move-fast": "150ms",
    "move-base": "250ms",
    "move-join": "460ms",
    "move-run": "1400ms",
    "move-curve": "cubic-bezier(0.2, 0.7, 0.2, 1)",
}


def css_variables() -> dict[str, str]:
    """Return all values as CSS variables with the prefix ``--rw-``."""
    values = dict(COLORS)
    for number, kind in enumerate(KINDS, 1):
        values[f"kind-{number}"] = kind.line
        values[f"kind-{number}-fill"] = kind.fill
    values["font-text"] = FONT_TEXT
    values["font-mono"] = FONT_MONO
    for name, font in FONT_SIZES.items():
        values[f"{name}-size"] = f"{font.size}px"
        values[f"{name}-line"] = f"{font.line}px"
        values[f"{name}-weight"] = str(font.weight)
    values |= {f"space-{space}": f"{space}px" for space in SPACES}
    values |= {name: f"{height}px" for name, height in CONTROLS.items()}
    values |= {f"radius-{name}": f"{radius}px" for name, radius in RADII.items()}
    values |= {f"shadow-{name}": shadow for name, shadow in SHADOWS.items()}
    values |= MOVES
    return {f"--rw-{name}": value for name, value in values.items()}
