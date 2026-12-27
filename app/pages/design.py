"""The page that shows the design system. It exists only in development."""

from appkit_user.authentication.templates import authenticated_page
from reflex.utils.exec import is_prod_mode
from runewright_ui.design.gallery import gallery

from app.components.templates import app_layout


def add_design_page() -> None:
    """Add ``/design``, but not in production."""
    if is_prod_mode():
        return
    authenticated_page(route="/design", title="Design system", template=app_layout)(
        gallery
    )
