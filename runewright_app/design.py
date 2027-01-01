"""How the pages look that belong to the server, if Runewright runs alone."""

from appkit_apps.site import SiteDesign
from runewright_ui.design.theme import create_runewright_theme

from runewright_app.components.frame import app_frame
from runewright_app.components.login import login_view
from runewright_app.components.templates import account_page, public_page

DESIGN = SiteDesign(
    template=account_page(app_frame),
    public_template=public_page,
    login=login_view,
    stylesheets=("css/react-zoom.css", "css/appkit.css"),
    theme=create_runewright_theme(),
)
