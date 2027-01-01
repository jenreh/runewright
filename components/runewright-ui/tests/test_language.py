"""A person chooses the language of the app, and every text follows."""

import json
import re
from pathlib import Path
from typing import Any, cast

import pytest
import reflex as rx
from runewright_ui.language import (
    LanguageState,
    SpeakLanguage,
    switch_language,
    text,
)
from runewright_ui.texts import speak
from runewright_ui.texts import text as sentence

ROOT = Path(__file__).parents[3]


@pytest.fixture(autouse=True)
def _english_again() -> Any:
    yield
    speak("en")


def test_a_page_holds_both_languages_and_the_browser_chooses() -> None:
    label = str(text("action.cancel"))

    assert "language_state.language" in label
    assert sentence("action.cancel", "en") in label
    assert sentence("action.cancel", "de") in label


def test_a_gap_can_hold_a_value_of_the_browser() -> None:
    label = str(text("state.checked", person=LanguageState.language))

    assert "Checked by " in label
    assert json.dumps("Geprüft von ") in label
    assert "<reflex.Var>" not in label


def test_a_part_with_its_own_language_ignores_the_choice() -> None:
    """The customer reads the workshop in their language, whoever shows it."""
    assert str(text("action.cancel", "de")) == '"Abbrechen"'


def test_a_sentence_of_the_server_follows_the_spoken_language() -> None:
    assert sentence("action.cancel") == "Cancel"

    speak("de")

    assert sentence("action.cancel") == "Abbrechen"
    assert sentence("action.cancel", "en") == "Cancel"


@pytest.mark.parametrize(
    ("stored", "expected"), [("de", "Abbrechen"), ("en", "Cancel"), ("xx", "Cancel")]
)
async def test_an_event_speaks_the_language_of_its_person(
    stored: str, expected: str
) -> None:
    """The browser sends the stored value, so it can be anything."""
    root = rx.State(_reflex_internal_init=True)
    (await root.get_state(LanguageState)).language = stored
    speak("de" if stored != "de" else "en")

    answer = await SpeakLanguage().preprocess(
        app=cast(Any, None), state=root, event=cast(Any, None)
    )

    assert answer is None, "the event goes on"
    assert sentence("action.cancel") == expected


def test_the_switch_names_the_other_language_in_that_language() -> None:
    assert sentence("language.other", "en") == "Deutsch"
    assert sentence("language.other", "de") == "English"


def test_the_switch_stores_the_choice_where_the_state_reads_it() -> None:
    script = str(switch_language())
    stored = LanguageState.get_fields()["language"].default

    assert isinstance(stored, rx.LocalStorage)
    assert str(stored.name) in script
    assert "location.reload()" in script


def test_components_take_their_texts_from_the_language_module() -> None:
    """A text of ``runewright_ui.texts`` would stay English in the browser."""
    parts = [
        *ROOT.glob("components/*/src/*/components/*.py"),
        *ROOT.glob("components/runewright-ui/src/*/kit/*.py"),
        *ROOT.glob("components/runewright-ui/src/*/design/*.py"),
        *ROOT.glob("components/*/src/*/pages.py"),
        *ROOT.glob("app/components/*.py"),
        *ROOT.glob("app/pages/*.py"),
    ]
    fixed = re.compile(r"from runewright_ui\.texts import .*\btext\b")

    assert parts
    assert [p.name for p in parts if fixed.search(p.read_text("utf-8"))] == []
