"""The profile page shows the account and its passkeys."""

from reflex_base.registry import RegistrationContext

from tests.support.components import first_event, walk

from app.app import app  # noqa: F401
from app.pages.profile import profile_view


def test_the_profile_page_is_registered() -> None:
    pages = RegistrationContext.ensure_context().decorated_pages

    assert "/profile" in [options.get("route") for _, options in pages]


def test_the_profile_has_a_title_and_manages_passkeys() -> None:
    from appkit_user.user_management.states.passkey_states import PasskeyProfileState

    view = profile_view()
    loaded = [
        first_event(c, "on_mount").handler
        for c in walk(view)
        if "on_mount" in c.event_triggers
    ]

    assert '"Profil"' in str(view)
    assert PasskeyProfileState.load_passkeys in loaded
