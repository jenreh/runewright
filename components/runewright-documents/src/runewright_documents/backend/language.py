"""The languages of a text, found by its smallest words."""

import re
from typing import Final

from runewright_ui.texts import Language

_WORDS: Final[dict[Language, frozenset[str]]] = {
    "de": frozenset(
        [
            "der",
            "die",
            "das",
            "und",
            "ist",
            "mit",
            "für",
            "von",
            "den",
            "dem",
            "ein",
            "eine",
            "nicht",
            "auf",
            "zu",
            "bei",
        ]
    ),
    "en": frozenset(
        [
            "the",
            "and",
            "is",
            "of",
            "to",
            "with",
            "for",
            "that",
            "are",
            "on",
            "at",
            "by",
            "from",
            "this",
            "not",
            "or",
        ]
    ),
}
_ENOUGH: Final = 2
_SHARE: Final = 0.2
"""A few words of another language do not make a second language."""


def languages_of(text: str) -> list[str]:
    """Return the languages of *text*, the most frequent one first."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    counts: dict[str, int] = {
        language: sum(word in small for word in words)
        for language, small in _WORDS.items()
    }
    least = max(_ENOUGH, _SHARE * sum(counts.values()))
    found = [language for language, count in counts.items() if count >= least]
    return sorted(found, key=lambda language: -counts[language])
