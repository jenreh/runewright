"""The custom login keeps AppKit's sign-in actions and accessible form fields."""

import json
import re
from collections.abc import Callable, Iterator
from typing import Any

import pytest
import reflex as rx
from reflex.components.core.cond import Cond
from reflex_base.registry import RegistrationContext

from app.app import app  # noqa: F401


def _login_page() -> tuple[Callable[[], rx.Component], dict[str, Any]]:
    for page, options in RegistrationContext.ensure_context().decorated_pages:
        if options.get("route") == "/login":
            return page, options
    raise AssertionError("The login page is not registered")


def _components(component: rx.Component) -> Iterator[rx.Component]:
    yield component
    for child in component.children:
        yield from _components(child)


def _sso_tiles(
    component: rx.Component, condition: str = ""
) -> Iterator[tuple[rx.Component, str]]:
    """Yield each sign-in tile with the innermost condition that shows it."""
    if component.tag == "Button" and "rw-login-sso-tile" in str(component.class_name):
        yield component, condition
    if isinstance(component, Cond):
        condition = str(component.cond)
    for child in component.children:
        yield from _sso_tiles(child, condition)


def test_login_identifies_the_brand_and_heads_the_form() -> None:
    page, _ = _login_page()
    component = page()
    rendered = str(component)

    assert 'alt:"Runewright"' in rendered
    title = next(
        c for c in _components(component) if c.tag == "Title" and str(c.order) == "1"
    )
    assert "Willkommen" in str(title)


def test_login_has_labeled_fields_and_supports_password_managers() -> None:
    from appkit_user.authentication.states import LoginState

    page, _ = _login_page()
    component = page()
    rendered = str(component)

    assert 'label:"E-Mail"' in rendered
    assert 'label:"Passwort"' in rendered
    assert 'name:"username"' in rendered
    assert 'name:"password"' in rendered
    assert 'autoComplete:"username webauthn"' in rendered
    assert 'autoComplete:"current-password"' in rendered
    assert 'type:"email"' in rendered
    assert "autoFocus:true" in rendered
    form = next(c for c in _components(component) if "on_submit" in c.event_triggers)
    assert form.event_triggers["on_submit"].events[0].handler == (
        LoginState.login_with_password
    )
    assert "error_message" in rendered
    assert "is_loading" in rendered
    assert 'href:"/password-reset"' in rendered
    assert json.dumps("Passwort vergessen?")[1:-1] in rendered


def test_login_shows_a_provider_only_when_it_is_available() -> None:
    page, _ = _login_page()
    tiles = list(_sso_tiles(page()))

    expected = {
        "Google": "enable_google_oauth",
        "Apple": "enable_apple_oauth",
        "Microsoft": "enable_azure_oauth",
        "Passkey": "enable_passkeys",
        "GitHub": "enable_github_oauth",
    }
    assert len(tiles) == len(expected)
    for (tile, condition), (name, flag) in zip(tiles, expected.items(), strict=True):
        assert name in str(tile)
        assert re.findall(r"enable_[a-z]+(?:_oauth)?", condition) == [flag]
        assert str(tile.type) == '"button"'
        assert "on_click" in tile.event_triggers


@pytest.mark.parametrize(
    ("name", "provider"),
    [
        ("Google", "google"),
        ("Apple", "apple"),
        ("Microsoft", "azure"),
        ("GitHub", "github"),
    ],
)
def test_login_starts_the_oauth_login_of_the_provider(name: str, provider: str) -> None:
    from appkit_user.authentication.states import LoginState

    page, _ = _login_page()
    tile = next(
        tile
        for tile, _ in _sso_tiles(page())
        if f"Mit {name} anmelden" in str(tile.aria_label)
    )
    click = tile.event_triggers["on_click"].events[0]
    routes = {
        options.get("route")
        for _, options in RegistrationContext.ensure_context().decorated_pages
    }

    assert click.handler == LoginState.login_with_provider
    assert [str(value) for _, value in click.args] == [f'"{provider}"']
    # The provider sends the browser back to this page.
    assert f"/oauth/{provider}/callback" in routes


def test_login_keeps_configured_oauth_providers_and_clears_the_old_token() -> None:
    from appkit_user.authentication.states import LoginState

    page, options = _login_page()
    rendered = str(page())

    for provider in ("azure", "github", "google", "apple"):
        assert f"enable_{provider}_oauth" in rendered
    assert "login_with_provider" in rendered
    assert "Passkey" in rendered
    handlers = options["on_load"]
    if not isinstance(handlers, list):
        handlers = [handlers]
    assert LoginState.clear_session_storage_token in handlers


def test_login_signs_in_with_a_passkey() -> None:
    from appkit_user.authentication.states import LoginState

    page, _ = _login_page()
    component = page()

    clicks = [
        c.event_triggers["on_click"].events[0].handler
        for c in _components(component)
        if "on_click" in c.event_triggers
    ]
    assert LoginState.login_with_passkey in clicks
    assert "enable_passkeys" in str(component)


def test_login_suggests_saved_passkeys_in_the_email_field() -> None:
    from appkit_user.authentication.states import LoginState

    page, _ = _login_page()
    form = next(c for c in _components(page()) if "on_submit" in c.event_triggers)

    assert form.event_triggers["on_mount"].events[0].handler == (
        LoginState.offer_passkey_autofill
    )
