"""All values of the design system. No other file may contain a color or a font size.

The values are the ones of the boards, see section 1 of the design system.

Python is the only source. ``uv run python -m runewright_ui.design.tokens`` writes the
values into ``tokens.css`` as CSS variables, and ``theme.py`` turns them into the Mantine
theme. The graph reads the colors directly, because
Cytoscape paints on a canvas and cannot read CSS variables.
"""

from pathlib import Path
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
    # The gray scale of Mantine in dark mode: 0 is the text, 7 the background.
    "dark": [
        "#E9EFEC",
        "#C6D2CD",
        "#A9B9B3",
        "#657A71",
        "#3E4C46",
        "#26332E",
        "#1A2C26",
        "#12201C",
        "#0C1512",
        "#060B09",
    ],
}
"""Ten shades of each color, from light to dark, because Mantine needs exactly ten."""

_RUNE, _GRAY, _OCHRE, _RED, _DARK = PALETTES.values()

COLORS: Final[dict[str, str]] = {
    "ground": _GRAY[1],
    "surface": "#FFFFFF",
    "row-hover": "#EEF3F1",
    "control-ground": "#E9EEEC",
    "track": "#CFD8D4",
    "line": _GRAY[3],
    "line-strong": _GRAY[4],
    "line-dashed": "#9FB0A9",
    "line-graph": "#94A39C",
    "line-control": _GRAY[5],
    "ink": _GRAY[9],
    "ink-muted": _GRAY[6],
    "ink-faint": "#6B7A74",
    "placeholder": "#757575",
    "accent": _RUNE[6],
    "accent-dark": _RUNE[7],
    "accent-soft": _RUNE[1],
    "accent-line": _RUNE[3],
    "accent-mark": _RUNE[2],
    "wait": _OCHRE[6],
    "wait-dark": _OCHRE[7],
    "wait-mark": _OCHRE[4],
    "wait-soft": _OCHRE[1],
    "danger": _RED[6],
    "danger-soft": _RED[0],
    # A dialog: the veil over the page, its own ground and its edge.
    "overlay": "rgba(18, 32, 28, 0.5)",
    "dialog-ground": "#FFFFFF",
    "dialog-line": "#FFFFFF",
    "ink-read": _GRAY[8],
    "map-tick": "#B9C6C0",
    "preview-ground": "#E6EBE9",
    "sketch-line": "#B4C0BB",
    "sketch-box": "#7F918A",
    "sketch-fill": "#EDF1EF",
    "document-1": "#1F5FBF",
    "document-2": "#7B8A84",
    "document-3": _GRAY[7],
    "picture-ground": "#E6EEEB",
    "picture-line": "#B5C6BF",
    "picture-ring": "#5D6D66",
    "dock-ground": _GRAY[9],
    "dock-text": "#FFFFFF",
    "dock-accent": "#6FD6BC",
    "dock-wait": _OCHRE[3],
    "dock-muted": "#A9B9B3",
    "dock-line": "#4A5E56",
    "dock-track": "#33463F",
    "dock-ring": "#3A4D46",
}
"""Colors by their use. A name never says which color it is."""

DARK_COLORS: Final[dict[str, str]] = {
    "ground": _DARK[8],
    "surface": _DARK[7],
    "row-hover": _DARK[6],
    "control-ground": _DARK[8],
    "track": _DARK[4],
    "line": _DARK[5],
    "line-strong": _DARK[4],
    "line-dashed": _DARK[3],
    "line-graph": _DARK[3],
    "line-control": _DARK[3],
    "ink": _DARK[0],
    "ink-muted": _DARK[2],
    "ink-faint": "#93A59E",
    "placeholder": "#93A59E",
    "accent": "#6FD6BC",
    "accent-dark": "#9BE3D0",
    "accent-soft": "#16382E",
    "accent-line": _RUNE[5],
    "accent-mark": "#1D4A3C",
    "wait": _OCHRE[3],
    "wait-dark": _OCHRE[2],
    "wait-mark": _OCHRE[3],
    "wait-soft": "#3B2A0C",
    "danger": "#E8907E",
    "danger-soft": "#3A1C16",
    "overlay": "rgba(2, 5, 4, 0.76)",
    "dialog-ground": _DARK[6],
    "dialog-line": _DARK[3],
    "ink-read": _DARK[1],
    "map-tick": _DARK[3],
    "preview-ground": _DARK[9],
    "sketch-line": _DARK[4],
    "sketch-box": _DARK[2],
    "sketch-fill": _DARK[5],
    "document-1": "#8FBDF0",
    "document-2": _DARK[2],
    "document-3": _DARK[1],
    "picture-ground": _DARK[6],
    "picture-line": "#3E574E",
    "picture-ring": "#9DB3AB",
    "dock-ground": _DARK[9],
    "dock-text": "#FFFFFF",
    "dock-accent": "#6FD6BC",
    "dock-wait": _OCHRE[3],
    "dock-muted": _DARK[2],
    "dock-line": _DARK[3],
    "dock-track": "#33463F",
    "dock-ring": "#3A4D46",
}
"""The same uses in dark mode. The boards have none, so these values are our own."""

PEOPLE: Final[tuple[str, ...]] = (
    "#0B6B58",
    "#2E4A8A",
    "#8A5200",
    "#97395F",
    "#774089",
    "#17697B",
)
"""``person-1`` to ``person-6``, behind white initials. They are the same in both modes."""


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

DARK_KINDS: Final[tuple[Kind, ...]] = (
    Kind("#B0AFEA", "#242A35"),
    Kind("#8FBDF0", "#1F2F35"),
    Kind("#6FC8DA", "#1B3133"),
    Kind("#B4C76A", "#263322"),
    Kind("#E8AF62", "#2D3021"),
    Kind("#EC9A8B", "#2E2D29"),
    Kind("#E897B8", "#2D2C30"),
    Kind("#CE9ADB", "#2A2D34"),
)
"""The kinds in dark mode."""


class FontSize(NamedTuple):
    """Size and line height in px, the weight, and the letter spacing in em."""

    size: int
    line: int
    weight: int
    spacing: float = 0


FONT_SIZES: Final[dict[str, FontSize]] = {
    "text-10": FontSize(10, 14, 700),
    "text-11": FontSize(11, 15, 700),
    "text-12": FontSize(12, 16, 500),
    "text-13": FontSize(13, 18, 400),
    "text-14": FontSize(14, 20, 400),
    "text-15": FontSize(15, 20, 400),
    "text-16": FontSize(16, 22, 400),
    "text-18": FontSize(18, 27, 400),
    "title-15": FontSize(15, 20, 700),
    "title-16": FontSize(16, 21, 700),
    "title-17": FontSize(17, 22, 700, -0.01),
    "title-18": FontSize(18, 24, 700, -0.01),
    "title-19": FontSize(19, 27, 700),
    "title-20": FontSize(20, 26, 700, -0.01),
    "title-21": FontSize(21, 26, 700, -0.015),
    "title-22": FontSize(22, 20, 700, -0.02),
    "title-24": FontSize(24, 30, 700, -0.015),
    "title-26": FontSize(26, 32, 700, -0.02),
    "title-28": FontSize(28, 34, 700, -0.02),
    "title-30": FontSize(30, 36, 700, -0.02),
    "title-32": FontSize(32, 68, 500, -0.015),
    "title-34": FontSize(34, 40, 700, -0.025),
    "title-42": FontSize(42, 48, 700, -0.03),
    "title-52": FontSize(52, 60, 700, -0.03),
}
"""All sizes of the boards. The number in a name is the size in px."""

FONT_TEXT: Final = "'Hanken Grotesk Variable', 'Helvetica Neue', Arial, sans-serif"
FONT_MONO: Final = "'Geist Mono Variable', ui-monospace, Menlo, monospace"

SPACES: Final[tuple[int, ...]] = (4, 8, 12, 16, 24, 32)

CONTROLS: Final[dict[str, int]] = {
    "control-lg": 46,
    "control-md": 44,
    "control-sm": 40,
    "chip": 24,
}
"""Heights in px."""

RADII: Final[tuple[int, ...]] = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18)

SHADOWS: Final[dict[str, str]] = {
    "raised": "0 2px 8px rgba(18, 32, 28, 0.06)",
    "hover": "0 8px 24px rgba(18, 32, 28, 0.1)",
    "page": "0 1px 2px rgba(18, 32, 28, 0.12), 0 10px 30px rgba(18, 32, 28, 0.08)",
    "control": "0 6px 20px rgba(18, 32, 28, 0.14)",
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


def _color_variables(colors: dict[str, str], kinds: tuple[Kind, ...]) -> dict[str, str]:
    values = dict(colors)
    for number, kind in enumerate(kinds, 1):
        values[f"kind-{number}"] = kind.line
        values[f"kind-{number}-fill"] = kind.fill
    return values


def _prefixed(values: dict[str, str]) -> dict[str, str]:
    return {f"--rw-{name}": value for name, value in values.items()}


def css_variables() -> dict[str, str]:
    """Return all values as CSS variables with the prefix ``--rw-``."""
    values = _color_variables(COLORS, KINDS)
    values |= {f"person-{number}": color for number, color in enumerate(PEOPLE, 1)}
    values["font-text"] = FONT_TEXT
    values["font-mono"] = FONT_MONO
    for name, font in FONT_SIZES.items():
        values[f"{name}-size"] = f"{font.size}px"
        values[f"{name}-line"] = f"{font.line}px"
        values[f"{name}-weight"] = str(font.weight)
        values[f"{name}-spacing"] = f"{font.spacing}em"
    values |= {f"space-{space}": f"{space}px" for space in SPACES}
    values |= {name: f"{height}px" for name, height in CONTROLS.items()}
    values |= {f"radius-{radius}": f"{radius}px" for radius in RADII}
    values |= {f"shadow-{name}": shadow for name, shadow in SHADOWS.items()}
    values |= MOVES
    return _prefixed(values)


def dark_css_variables() -> dict[str, str]:
    """Return the variables that change in dark mode."""
    return _prefixed(_color_variables(DARK_COLORS, DARK_KINDS))


def _rule(selector: str, variables: dict[str, str]) -> str:
    lines = [f"    {name}: {value};" for name, value in variables.items()]
    return "\n".join([f"{selector} {{", *lines, "}", ""])


def tokens_css() -> str:
    """Return the style sheet with all tokens."""
    # Reflex puts the class "dark" on the page in dark mode.
    return _rule(":root", css_variables()) + _rule(".dark", dark_css_variables())


if __name__ == "__main__":
    Path(__file__).with_name("tokens.css").write_text(tokens_css(), encoding="utf-8")
