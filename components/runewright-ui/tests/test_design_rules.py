"""Pages use the tokens and load nothing from other servers."""

import re
from pathlib import Path

import pytest
from runewright_ui.design.tokens import DARK_COLORS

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


def test_the_buttons_of_a_dialog_stay_in_view_like_its_title() -> None:
    rules = (ROOT / "assets/css/runewright.css").read_text(encoding="utf-8")
    block = re.search(r"^\.rw-dialog-buttons \{([^}]*)\}", rules, re.MULTILINE)

    assert block
    for part in ("position: sticky;", "bottom: 0;", "background-color:"):
        assert part in block[1]


def test_no_rule_reaches_into_the_buttons_of_a_dialog() -> None:
    """A button is made of spans. Another display moves its label to the top."""
    rules = (ROOT / "assets/css/runewright.css").read_text(encoding="utf-8")

    assert re.findall(r"^.*footer\s+span\b.*$", rules, re.MULTILINE) == []


def test_a_dialog_stands_out_from_the_page_behind_it() -> None:
    """In dark mode a shadow is hardly seen, so the dialog needs its own colors."""
    assert DARK_COLORS["dialog-ground"] != DARK_COLORS["surface"]
    assert DARK_COLORS["dialog-line"] != DARK_COLORS["dialog-ground"]
    rules = (ROOT / "assets/css/runewright.css").read_text(encoding="utf-8")
    for name in ("overlay", "dialog-ground", "dialog-line"):
        assert f"var(--rw-{name})" in rules


def test_the_page_behind_a_dialog_is_blurred() -> None:
    rules = (ROOT / "assets/css/runewright.css").read_text(encoding="utf-8")
    block = re.search(
        r"^:root \.mantine-Modal-overlay \{([^}]*)\}", rules, re.MULTILINE
    )

    assert block
    assert "backdrop-filter: blur(" in block[1]
