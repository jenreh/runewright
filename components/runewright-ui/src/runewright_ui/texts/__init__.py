"""All texts of the app in English and German.

A person chooses the language of the app. The workshop and the shared link use the
language of the customer, so a part of a page can also have a fixed language.

Components take their texts from ``runewright_ui.language``, because the browser
chooses the language there. This module is for sentences that the server writes.
"""

import json
from contextvars import ContextVar
from importlib.resources import files
from typing import Any, Final, Literal, get_args

Language = Literal["en", "de"]

LANGUAGES: Final[tuple[Language, ...]] = get_args(Language)

TEXTS: Final[dict[Language, dict[str, str]]] = {
    language: json.loads(
        files(__name__).joinpath(f"{language}.json").read_text(encoding="utf-8")
    )
    for language in LANGUAGES
}

_spoken: Final[ContextVar[Language]] = ContextVar("spoken", default="en")


def speak(language: Language) -> None:
    """Use this language for the texts of the running event."""
    _spoken.set(language)


def text(key: str, language: Language | None = None, **values: Any) -> str:
    """Return a text and fill its gaps. Reflex variables are allowed as values."""
    return TEXTS[language or _spoken.get()][key].format(**values)
