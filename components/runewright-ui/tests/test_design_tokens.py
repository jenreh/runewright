"""The colors reach the contrast that section 3 of the design system asks for."""

import re

import pytest
from runewright_ui.design.tokens import (
    COLORS,
    DARK_COLORS,
    DARK_KINDS,
    FONT_SIZES,
    KINDS,
    PALETTES,
    PEOPLE,
    RADII,
    css_variables,
    dark_css_variables,
)

GROUNDS = ["surface", "ground", "row-hover"]
SCHEMES = pytest.mark.parametrize(
    "colors", [COLORS, DARK_COLORS], ids=["light", "dark"]
)


BOARD_COLORS = {
    "ground": "#F2F4F3",
    "row-hover": "#EEF3F1",
    "line": "#DCE2DF",
    "line-strong": "#C1CBC6",
    "line-control": "#7C8F87",
    "line-dashed": "#9FB0A9",
    "line-graph": "#94A39C",
    "ink": "#12201C",
    "ink-muted": "#52615B",
    "ink-faint": "#6B7A74",
    "accent": "#0B6B58",
    "wait": "#8A5200",
    "wait-mark": "#D9932B",
    "track": "#CFD8D4",
    "control-ground": "#E9EEEC",
    "picture-ground": "#E6EEEB",
    "dock-line": "#4A5E56",
    "map-tick": "#B9C6C0",
    "preview-ground": "#E6EBE9",
    "sketch-line": "#B4C0BB",
    "sketch-box": "#7F918A",
    "sketch-fill": "#EDF1EF",
    "ink-read": "#26332E",
    "document-1": "#1F5FBF",
    "document-2": "#7B8A84",
    "document-3": "#3E4C46",
}
"""Colors that a person has measured on the boards."""

BOARD_TEXTS = {
    "text-13": (13, 18, 400, 0),
    "text-15": (15, 20, 400, 0),
    "title-18": (18, 24, 700, -0.01),
    "title-21": (21, 26, 700, -0.015),
    "title-30": (30, 36, 700, -0.02),
    "title-34": (34, 40, 700, -0.025),
}
"""Size, line height, weight and letter spacing on the boards."""


def _luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    """Contrast of two colors as WCAG 2.2 defines it."""
    dark, light = sorted((_luminance(one), _luminance(other)))
    return (light + 0.05) / (dark + 0.05)


def test_contrast_of_black_and_white() -> None:
    assert contrast("#000000", "#FFFFFF") == pytest.approx(21)


@pytest.mark.parametrize("name", BOARD_COLORS)
def test_a_color_is_the_one_of_the_boards(name: str) -> None:
    assert COLORS[name] == BOARD_COLORS[name]


@pytest.mark.parametrize("name", BOARD_TEXTS)
def test_a_text_size_is_the_one_of_the_boards(name: str) -> None:
    assert FONT_SIZES[name] == BOARD_TEXTS[name]


def test_the_boards_have_15_different_corners() -> None:
    assert RADII == (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18)
    assert css_variables()["--rw-radius-14"] == "14px"


def test_the_first_people_have_the_colors_of_the_boards() -> None:
    assert PEOPLE[:3] == ("#0B6B58", "#2E4A8A", "#8A5200")
    assert css_variables()["--rw-person-2"] == "#2E4A8A"


@pytest.mark.parametrize("color", PEOPLE)
def test_the_initials_of_a_person_are_readable(color: str) -> None:
    assert contrast("#FFFFFF", color) >= 4.5


@SCHEMES
@pytest.mark.parametrize("ground", GROUNDS)
@pytest.mark.parametrize(
    "text", ["ink", "ink-muted", "accent", "accent-dark", "wait", "danger"]
)
def test_text_is_readable(colors: dict[str, str], text: str, ground: str) -> None:
    assert contrast(colors[text], colors[ground]) >= 4.5


@SCHEMES
@pytest.mark.parametrize(
    ("text", "ground"),
    [
        ("surface", "accent"),
        ("surface", "accent-dark"),
        ("surface", "danger"),
        ("accent", "accent-soft"),
        ("accent-dark", "accent-soft"),
        ("wait-dark", "wait-soft"),
        ("danger", "danger-soft"),
        ("dock-accent", "dock-ground"),
        ("dock-wait", "dock-ground"),
        ("dock-muted", "dock-ground"),
        ("dock-ground", "dock-accent"),
    ],
)
def test_text_on_a_color_is_readable(
    colors: dict[str, str], text: str, ground: str
) -> None:
    assert contrast(colors[text], colors[ground]) >= 4.5


@SCHEMES
@pytest.mark.parametrize("text", ["ink-faint", "placeholder"])
def test_faint_text_is_readable_on_a_surface(colors: dict[str, str], text: str) -> None:
    """The faint text of the boards has 4.1 on the ground, so it stays on white."""
    assert contrast(colors[text], colors["surface"]) >= 4.4


@SCHEMES
@pytest.mark.parametrize("ground", GROUNDS)
def test_border_of_a_checkbox_is_visible(colors: dict[str, str], ground: str) -> None:
    assert contrast(colors["line-control"], colors[ground]) >= 3


def test_there_are_eight_kinds() -> None:
    assert len(KINDS) == 8
    assert len({kind.line for kind in KINDS}) == 8


@pytest.mark.parametrize("number", range(1, 9))
def test_kind_is_readable_on_its_fill(number: int) -> None:
    for kind, colors in ((KINDS, COLORS), (DARK_KINDS, DARK_COLORS)):
        line, fill = kind[number - 1]
        assert contrast(line, fill) >= 5
        assert contrast(line, colors["surface"]) >= 5


def test_mantine_gets_ten_shades_of_each_color() -> None:
    assert set(PALETTES) == {"rune", "gray", "ochre", "red", "dark"}
    for name, shades in PALETTES.items():
        assert len(shades) == 10, name
        lights = [_luminance(shade) for shade in shades]
        assert lights == sorted(lights, reverse=True), name


def test_only_initials_are_smaller_than_12_px() -> None:
    small = [name for name, size in FONT_SIZES.items() if size.size < 12]

    assert small == ["text-10", "text-11"]


def test_every_color_is_a_css_variable() -> None:
    variables = css_variables()

    for name, value in COLORS.items():
        assert variables[f"--rw-{name}"] == value
    assert variables["--rw-kind-8"] == KINDS[7].line
    assert variables["--rw-kind-8-fill"] == KINDS[7].fill
    assert all(re.fullmatch(r"--rw-[a-z0-9-]+", name) for name in variables)


def test_dark_mode_changes_every_color_and_nothing_else() -> None:
    light, dark = css_variables(), dark_css_variables()

    colors = {f"--rw-{name}" for name in COLORS}
    kinds = {name for name in light if name.startswith("--rw-kind-")}
    assert "--rw-person-1" not in dark
    assert DARK_COLORS.keys() == COLORS.keys()
    assert dark.keys() == colors | kinds
    assert dark["--rw-surface"] == DARK_COLORS["surface"]
    assert dark["--rw-kind-8-fill"] == DARK_KINDS[7].fill
