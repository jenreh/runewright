"""A type gets an icon that fits its name."""

import pytest
from reflex_components_lucide.icon import LUCIDE_ICON_LIST
from runewright_ui.design.icons import FALLBACK_ICON, TYPE_ICONS, icon_for


@pytest.mark.parametrize(
    ("name", "icon"),
    [
        ("Device", "box"),
        ("Gerät", "box"),
        ("Component", "cpu"),
        ("Accessory", "puzzle"),
        ("Standard", "badge_check"),
        ("Specification", "gauge"),
        ("Interface", "plug"),
        ("Fault", "zap"),
        ("Indicator", "lightbulb"),
        ("Hazard", "triangle_alert"),
        ("Role", "user"),
        ("Software", "code_xml"),
        ("Procedure", "wrench"),
        ("Room", "door_open"),
    ],
)
def test_known_types(name: str, icon: str) -> None:
    assert icon_for(name) == icon


def test_the_last_word_counts() -> None:
    assert icon_for("Safety standard") == "badge_check"
    assert icon_for("TestDevice") == "box"


def test_a_german_compound_uses_its_last_part() -> None:
    assert icon_for("Messgerät") == "box"


def test_a_word_with_a_sharp_s() -> None:
    assert icon_for("Maß") == "ruler"


def test_a_short_word_inside_another_word_does_not_count() -> None:
    assert icon_for("Outlaw") == FALLBACK_ICON


def test_synonyms_are_used_if_the_name_is_unknown() -> None:
    assert icon_for("Skid", "Rahmen", "Gerät") == "box"


def test_an_unknown_type_gets_the_fallback() -> None:
    assert icon_for("Xyz") == FALLBACK_ICON
    assert icon_for("") == FALLBACK_ICON


def test_every_icon_exists_in_lucide() -> None:
    icons = {*TYPE_ICONS, FALLBACK_ICON}

    assert len(icons) >= 30
    assert icons <= set(LUCIDE_ICON_LIST)


def test_a_word_belongs_to_one_icon_only() -> None:
    words = [word for group in TYPE_ICONS.values() for word in group]

    assert len(words) == len(set(words))
    assert all(word == word.lower() for word in words)
