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
    css_variables,
    dark_css_variables,
)

GROUNDS = ["surface", "ground", "row-hover"]
SCHEMES = pytest.mark.parametrize(
    "colors", [COLORS, DARK_COLORS], ids=["light", "dark"]
)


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


@SCHEMES
@pytest.mark.parametrize("ground", GROUNDS)
@pytest.mark.parametrize(
    "text", ["ink", "ink-muted", "ink-faint", "accent", "accent-dark", "wait", "danger"]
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
@pytest.mark.parametrize("ground", GROUNDS)
def test_border_of_a_field_is_visible(colors: dict[str, str], ground: str) -> None:
    assert contrast(colors["line-control"], colors[ground]) >= 3


@SCHEMES
def test_border_on_the_dock_is_visible(colors: dict[str, str]) -> None:
    assert contrast(colors["dock-line"], colors["dock-ground"]) >= 3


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


def test_no_text_is_smaller_than_12_px() -> None:
    assert min(size.size for size in FONT_SIZES.values()) == 12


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
    assert DARK_COLORS.keys() == COLORS.keys()
    assert dark.keys() == colors | kinds
    assert dark["--rw-surface"] == DARK_COLORS["surface"]
    assert dark["--rw-kind-8-fill"] == DARK_KINDS[7].fill
