"""Pages use the tokens and load nothing from other servers."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[3]
TOKENS = ROOT / "components/runewright-ui/src/runewright_ui/design/tokens.py"

COLOR = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|\b(?:rgb|hsl)a?\(")
FONT_SIZE = re.compile(r"font[-_]?size[\"']?\s*[:=]\s*[\"']?\d", re.IGNORECASE)
REMOTE = re.compile(
    r"(?:@import|url\(|stylesheets|src=)[^\n]*https?://|fonts\.googleapis|"
    r"cdn\.|unpkg\.com|jsdelivr"
)


def _sources() -> list[Path]:
    python = [*ROOT.glob("app/**/*.py"), *ROOT.glob("components/*/src/**/*.py")]
    scripts = [*ROOT.glob("components/*/src/**/*.jsx")]
    return [path for path in python + scripts if path != TOKENS]


def _findings(pattern: re.Pattern[str], paths: list[Path]) -> list[str]:
    return [
        f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
        for path in paths
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if pattern.search(line)
    ]


@pytest.mark.parametrize("line", ['c="#0B6B58"', "color: rgba(1, 2, 3, .4)", "#fff"])
def test_the_pattern_finds_a_color(line: str) -> None:
    assert COLOR.search(line)


def test_the_pattern_finds_a_font_size() -> None:
    assert FONT_SIZE.search('font_size="13px"')
    assert FONT_SIZE.search("font-size: 13px")
    assert not FONT_SIZE.search("font-size: var(--rw-text-sm-size)")


def test_no_color_outside_the_tokens() -> None:
    rules = ROOT / "assets/css/runewright.css"

    assert _findings(COLOR, [*_sources(), rules]) == []


def test_no_font_size_outside_the_tokens() -> None:
    rules = ROOT / "assets/css/runewright.css"

    assert _findings(FONT_SIZE, [*_sources(), rules]) == []


def test_nothing_is_loaded_from_another_server() -> None:
    sheets = list((ROOT / "assets/css").glob("*.css"))

    assert _findings(REMOTE, [*_sources(), *sheets]) == []
