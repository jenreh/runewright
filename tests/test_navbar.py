"""The navigation of the signed-in pages."""

from app.components.navbar import app_navbar


def test_the_navigation_switches_the_color_mode() -> None:
    navbar = str(app_navbar())

    assert "Switch between light and dark" in navbar
    assert "toggleColorMode" in navbar
