"""The Mantine theme is built from the tokens."""

from collections.abc import Iterator

import appkit_mantine as mn
import pytest
from runewright_ui.design.theme import create_runewright_theme, set_runewright_theme
from runewright_ui.design.tokens import COLORS, PALETTES


@pytest.fixture
def restored_theme() -> Iterator[None]:
    before = mn.get_app_theme()
    yield
    mn.set_app_theme(before)


def test_the_main_color_is_the_accent() -> None:
    theme = create_runewright_theme()

    primary = theme["colors"][theme["primaryColor"]]
    assert primary[theme["primaryShade"]] == COLORS["accent"]
    assert primary[theme["primaryShade"] + 1] == COLORS["accent-dark"]


def test_text_has_the_color_ink() -> None:
    assert create_runewright_theme()["black"] == COLORS["ink"]


def test_all_palettes_are_in_the_theme() -> None:
    assert create_runewright_theme()["colors"] == PALETTES


def test_font_sizes_have_a_line_height() -> None:
    theme = create_runewright_theme()

    assert theme["fontSizes"]["md"] == "14px"
    assert theme["lineHeights"]["md"] == "20px"
    assert theme["fontSizes"].keys() == theme["lineHeights"].keys()


def test_the_sizes_are_the_ones_of_the_boards() -> None:
    theme = create_runewright_theme()

    assert theme["headings"]["sizes"]["h1"] == {
        "fontSize": "30px",
        "lineHeight": "36px",
    }
    assert theme["headings"]["sizes"]["h2"] == {
        "fontSize": "18px",
        "lineHeight": "24px",
    }
    assert theme["radius"]["md"] == "10px"
    # Mantine derives the text size of a field from its size: "lg" is 15 px.
    assert theme["components"]["Input"]["defaultProps"]["size"] == "lg"
    assert theme["fontSizes"]["lg"] == "15px"
    # The boards use the letters of the system, which macOS draws a little bolder.
    assert theme["fontSmoothing"] is False


def test_the_fonts_of_the_app_are_used() -> None:
    theme = create_runewright_theme()

    assert theme["fontFamily"].startswith("'Hanken Grotesk Variable'")
    assert theme["headings"]["fontFamily"] == theme["fontFamily"]
    assert theme["fontFamilyMonospace"].startswith("'Geist Mono Variable'")


def test_less_movement_is_respected() -> None:
    assert create_runewright_theme()["respectReducedMotion"] is True


@pytest.mark.usefixtures("restored_theme")
def test_the_app_gets_the_theme() -> None:
    set_runewright_theme()

    assert mn.get_app_theme() == create_runewright_theme()
