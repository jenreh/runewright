"""The style sheets and the fonts come with the package, so that every server has them."""

import re
from pathlib import Path

from runewright_ui.design.provider import FONTS, with_design
from runewright_ui.design.styles import RULES, TOKENS
from runewright_ui.design.tokens import css_variables, dark_css_variables, tokens_css

ROOT = Path(__file__).parents[3]
DESIGN = ROOT / "components/runewright-ui/src/runewright_ui/design"


def test_each_font_is_installed_and_loaded() -> None:
    imports = with_design("the page")._get_all_imports()

    for name, version in FONTS.items():
        assert version[0].isdigit(), "the version must be fixed"
        assert f"{name}@{version}" in imports
    assert {f"{name}/index.css" for name in FONTS} <= {
        variable.tag for variable in imports[""]
    }


def test_the_file_with_the_tokens_is_up_to_date() -> None:
    """Write it again with ``uv run python -m runewright_ui.design.tokens``."""
    assert (DESIGN / "tokens.css").read_text("utf-8") == tokens_css()


def test_the_tokens_are_css_variables() -> None:
    light, dark = tokens_css().split("\n.dark {")

    for name, value in css_variables().items():
        assert f"    {name}: {value};" in light
    for name, value in dark_css_variables().items():
        assert f"    {name}: {value};" in dark


def test_the_style_sheets_are_served_by_the_app() -> None:
    assert TOKENS.startswith("/external/")
    assert RULES.startswith("/external/")


def test_no_rule_changes_the_pages_of_another_app() -> None:
    """A host shows several apps, and their style sheets are all on each page."""
    css = re.sub(
        r"/\*.*?\*/", "", (DESIGN / "runewright.css").read_text("utf-8"), flags=re.S
    )
    selectors = [
        " ".join(selector.split())
        for rule in re.findall(r"([^{};]+)\{", css)
        for selector in re.split(r",(?![^(]*\))", rule)
    ]
    is_step = re.compile(r"from|to|[\d.]+%|@.*")

    strangers = [
        selector
        for selector in selectors
        if not is_step.fullmatch(selector)
        and ".rw-" not in selector
        and ":has(.app-runewright)" not in selector
    ]
    assert strangers == []


def test_the_app_only_uses_known_variables() -> None:
    """A variable is a token, or the style sheet sets it itself."""
    sources = (DESIGN / "runewright.css", ROOT / "runewright_app/components/login.py")
    used = {
        name
        for source in sources
        for name in re.findall(r"var\((--rw-[\w-]+)", source.read_text("utf-8"))
    }

    own = set(re.findall(r"^    (--rw-[\w-]+):", sources[0].read_text("utf-8"), re.M))
    # The page sets the place of a word in its sentence.
    own.add("--rw-word")

    assert used, "no token is used"
    assert used <= set(css_variables()) | own
