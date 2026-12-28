"""The profile page shows the account and its passkeys."""

from collections.abc import Iterator

import reflex as rx
from reflex_base.registry import RegistrationContext

from app.app import app  # noqa: F401
from app.components.navbar import app_navbar
from app.pages.profile import profile_view


def _components(component: rx.Component) -> Iterator[rx.Component]:
    yield component
    for child in component.children:
        yield from _components(child)


def test_the_profile_page_is_registered() -> None:
    pages = RegistrationContext.ensure_context().decorated_pages

    assert "/profile" in [options.get("route") for _, options in pages]


def test_the_profile_has_a_title_and_manages_passkeys() -> None:
    from appkit_user.user_management.states.passkey_states import PasskeyProfileState

    view = profile_view()
    loaded = [
        c.event_triggers["on_mount"].events[0].handler
        for c in _components(view)
        if "on_mount" in c.event_triggers
    ]

    assert '"Profil"' in str(view)
    assert PasskeyProfileState.load_passkeys in loaded


def test_the_navigation_leads_to_the_profile() -> None:
    assert "/profile" in str(app_navbar())
