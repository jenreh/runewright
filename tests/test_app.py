"""The app starts with the design system, and its pages need a session."""

from hashlib import sha256
from pathlib import Path

import appkit_mantine as mn
import pytest
from appkit_user.authentication.route_access import is_public_route
from runewright_ui.design.styles import RULES, TOKENS
from runewright_ui.design.theme import create_runewright_theme
from runewright_ui.language import SpeakLanguage

from runewright_app.main import app


def test_the_app_uses_the_theme() -> None:
    assert mn.get_app_theme() == create_runewright_theme()


def test_the_style_sheets_come_from_the_app() -> None:
    assert {TOKENS, RULES} <= set(app.stylesheets)
    assert not [sheet for sheet in app.stylesheets if "//" in sheet]


def test_every_page_links_the_favicon() -> None:
    from rxconfig import config

    # The address follows the content, so a browser drops the icon it has saved.
    version = sha256(Path("assets/favicon.ico").read_bytes()).hexdigest()[:8]
    href = config.prepend_frontend_path(f"/favicon.ico?v={version}")
    links = [str(component) for component in app.head_components]

    assert any('rel:"icon"' in link and f'href:"{href}"' in link for link in links)


@pytest.mark.parametrize("route", ["/design", "/profile", "/admin/models"])
def test_a_page_needs_a_session(route: str) -> None:
    assert not is_public_route(route)


def test_every_event_speaks_the_language_of_its_person() -> None:
    assert any(isinstance(each, SpeakLanguage) for each in app._middlewares)


def test_the_color_mode_follows_the_system() -> None:
    from rxconfig import config

    assert config.default_color_mode == "system"
