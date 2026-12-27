"""The custom login keeps AppKit's sign-in actions and accessible form fields."""

import json
from collections.abc import Callable, Iterator
from typing import Any

import pytest
import reflex as rx
from reflex_base.registry import RegistrationContext

from app.app import app  # noqa: F401
from app.pages import login


def _login_page() -> tuple[Callable[[], rx.Component], dict[str, Any]]:
    for page, options in RegistrationContext.ensure_context().decorated_pages:
        if options.get("route") == "/login":
            return page, options
    raise AssertionError("The login page is not registered")


def _components(component: rx.Component) -> Iterator[rx.Component]:
    yield component
    for child in component.children:
        yield from _components(child)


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
    assert 'autoComplete:"username"' in rendered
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


def test_login_shows_three_inert_sso_tiles_in_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(login, "is_prod_mode", lambda: False)
    page, _ = _login_page()
    component = page()
    tiles = [
        c
        for c in _components(component)
        if c.tag == "Button" and "rw-login-sso-tile" in str(c.class_name)
    ]

    assert len(tiles) == 3
    for tile, name in zip(tiles, ("Microsoft", "Passkey", "GitHub"), strict=True):
        assert name in str(tile)
        assert "on_click" not in tile.event_triggers
        assert str(tile.type) == '"button"'
    assert "LucideFingerprint" in str(tiles[1])


def test_login_keeps_configured_oauth_providers_and_clears_the_old_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from appkit_user.authentication.states import LoginState

    monkeypatch.setattr(login, "is_prod_mode", lambda: True)
    page, options = _login_page()
    rendered = str(page())

    for provider in ("azure", "github", "google", "apple"):
        assert f"enable_{provider}_oauth" in rendered
    assert "login_with_provider" in rendered
    assert "Passkey" not in rendered
    handlers = options["on_load"]
    if not isinstance(handlers, list):
        handlers = [handlers]
    assert LoginState.clear_session_storage_token in handlers
