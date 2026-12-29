"""The plugin delivers the fonts and keeps the app in light mode."""

import re
from pathlib import Path

from runewright_ui.design.plugin import DesignPlugin
from runewright_ui.design.tokens import css_variables, dark_css_variables

ROOT = Path(__file__).parents[3]


def test_each_font_is_installed_and_loaded() -> None:
    plugin = DesignPlugin()
    packages = plugin.get_frontend_dependencies()

    assert len(packages) == 2
    for package, sheet in zip(packages, plugin.get_stylesheet_paths()[1:], strict=True):
        name, _, version = package.rpartition("@")
        assert version[0].isdigit(), "the version must be fixed"
        assert sheet.startswith(f"{name}/")
        assert sheet.endswith(".css")


def test_the_tokens_reach_every_page_as_css_variables() -> None:
    plugin = DesignPlugin()
    ((path, css),) = plugin.get_static_assets()

    assert path == Path("styles/runewright-tokens.css")
    assert plugin.get_stylesheet_paths()[0] == f"./{path.name}"
    for name, value in css_variables().items():
        assert f"    {name}: {value};" in css


def test_dark_mode_has_its_own_colors() -> None:
    ((_, css),) = DesignPlugin().get_static_assets()
    dark = css[css.index("\n.dark {") :]

    for name, value in dark_css_variables().items():
        assert f"    {name}: {value};" in dark


def test_the_saved_color_mode_is_kept() -> None:
    assert not DesignPlugin().get_head_components()


def test_the_app_only_uses_known_variables() -> None:
    """A variable is a token, or the style sheet sets it itself."""
    sources = (ROOT / "assets/css/runewright.css", ROOT / "app/pages/login.py")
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
