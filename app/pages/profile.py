"""The account of the signed-in person: details, password and passkeys."""

import appkit_mantine as mn
import reflex as rx
from appkit_user.authentication.templates import authenticated_page
from appkit_user.user_management.components.user_profile import user_profile_view
from runewright_ui.texts import text

from app.components.templates import app_layout


def profile_view() -> rx.Component:
    return mn.stack(
        mn.title(text("profile.title", "de"), order=1),
        user_profile_view(w="100%"),
        w="100%",
        maw="800px",
        p="xl",
        gap="xl",
    )


@authenticated_page(
    route="/profile", title=text("profile.title", "de"), template=app_layout
)
def profile_page() -> rx.Component:
    return profile_view()
