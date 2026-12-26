"""All texts of the app in English and German.

The team works in English. The workshop and the shared link use the language of the
customer. A page therefore always knows its language when it is built.
"""

import json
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


def text(key: str, language: Language = "en", **values: Any) -> str:
    """Return a text and fill its gaps. Reflex variables are allowed as values."""
    return TEXTS[language][key].format(**values)
