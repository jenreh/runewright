"""All texts exist in both languages."""

import re

import pytest
from runewright_ui.texts import LANGUAGES, TEXTS, Language, text


def test_both_languages_have_the_same_keys() -> None:
    assert LANGUAGES == ("en", "de")
    assert TEXTS["en"].keys() == TEXTS["de"].keys()


@pytest.mark.parametrize("key", TEXTS["en"])
def test_both_languages_have_the_same_gaps(key: str) -> None:
    gaps = [sorted(re.findall(r"{(\w+)}", TEXTS[name][key])) for name in LANGUAGES]

    assert gaps[0] == gaps[1]


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_text_is_empty_or_ends_with_an_exclamation_mark(
    language: Language,
) -> None:
    for key, value in TEXTS[language].items():
        assert value.strip(), key
        assert "!" not in value, key


def test_a_gap_is_filled() -> None:
    assert text("state.checked", person="Lena K.") == "Checked by Lena K."
    assert text("state.checked", "de", person="Lena K.") == "Geprüft von Lena K."


def test_an_unknown_key_is_an_error() -> None:
    with pytest.raises(KeyError):
        text("no.such.key")
