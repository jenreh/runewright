"""The languages of a document."""

import pytest
from runewright_documents.backend.language import languages_of

from tests.support.documents import PUMP, PUMPE


@pytest.mark.parametrize(
    ("text", "languages"),
    [
        (PUMP, ["en"]),
        (PUMPE, ["de"]),
        (f"{PUMP} {PUMPE}", ["de", "en"]),
        (f"{PUMPE} " * 20 + PUMP, ["de"]),
        ("P-101 230 V 50 Hz", []),
        ("", []),
    ],
)
def test_the_languages_follow_from_small_words(text: str, languages: list[str]) -> None:
    assert languages_of(text) == languages
