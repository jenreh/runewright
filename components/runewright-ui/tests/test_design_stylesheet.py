"""The style sheet in assets/ has the same values as the tokens."""

import re
from pathlib import Path

from runewright_ui.design.stylesheet import TOKENS_CSS, render, write
from runewright_ui.design.tokens import css_variables

RULES_CSS = TOKENS_CSS.with_name("runewright.css")


def test_file_is_up_to_date() -> None:
    assert TOKENS_CSS.read_text(encoding="utf-8") == render(), (
        "Run: uv run --all-packages python -m runewright_ui.design.stylesheet"
    )


def test_every_variable_is_written_once() -> None:
    names = re.findall(r"^\s+(--[\w-]+):", render(), re.MULTILINE)

    assert names == list(css_variables())


def test_write_creates_the_file(tmp_path: Path) -> None:
    target = tmp_path / "tokens.css"

    write(target)

    assert target.read_text(encoding="utf-8") == render()


def test_the_rules_only_use_known_variables() -> None:
    used = set(re.findall(r"var\((--rw-[\w-]+)", RULES_CSS.read_text(encoding="utf-8")))

    assert used, "the style sheet uses no token"
    assert used <= set(css_variables())
