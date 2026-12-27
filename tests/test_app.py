"""The app starts with the design system, and its pages need a session."""

import appkit_mantine as mn
import pytest
from appkit_user.authentication.route_access import is_public_route
from runewright_ui.design.theme import create_runewright_theme

from app.app import app


def test_the_app_uses_the_theme() -> None:
    assert mn.get_app_theme() == create_runewright_theme()


def test_the_style_sheets_come_from_the_app() -> None:
    assert "css/runewright.css" in app.stylesheets
    assert not [sheet for sheet in app.stylesheets if "//" in sheet]


@pytest.mark.parametrize("route", ["/design", "/index", "/profile"])
def test_a_page_needs_a_session(route: str) -> None:
    assert not is_public_route(route)


def test_the_color_mode_follows_the_system() -> None:
    from rxconfig import config

    assert config.default_color_mode == "system"
