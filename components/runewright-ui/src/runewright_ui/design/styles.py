"""The style sheets of Runewright. They come with the package, so every server has them."""

from typing import Final

import reflex as rx

TOKENS: Final = rx.asset("tokens.css", shared=True)
RULES: Final = rx.asset("runewright.css", shared=True)
