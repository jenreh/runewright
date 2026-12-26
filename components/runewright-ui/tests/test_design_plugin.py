"""The plugin delivers the fonts and keeps the app in light mode."""

from runewright_ui.design.plugin import DesignPlugin


def test_each_font_is_installed_and_loaded() -> None:
    plugin = DesignPlugin()
    packages = plugin.get_frontend_dependencies()

    assert len(packages) == 2
    for package, sheet in zip(packages, plugin.get_stylesheet_paths(), strict=True):
        name, _, version = package.rpartition("@")
        assert version[0].isdigit(), "the version must be fixed"
        assert sheet.startswith(f"{name}/")
        assert sheet.endswith(".css")


def test_a_saved_dark_mode_is_replaced_before_the_page_starts() -> None:
    """Other apps on the same address can have saved it."""
    (script,) = DesignPlugin().get_head_components()

    assert str(script).startswith('jsx("script",{},"try { localStorage.setItem(')
    assert "'theme', 'light'" in str(script)
