"""Runs Runewright alone. ``rxconfig.py`` names this module."""

from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

import reflex as rx
from appkit_apps.standalone import run_standalone

from runewright_app.alone import DATA_FOLDER, configure
from runewright_app.plugin import plugin

if TYPE_CHECKING:
    from appkit_apps.site import SiteDesign


def _design() -> SiteDesign:
    # The layout contains states, which need the context of the running app.
    from runewright_app.design import DESIGN

    return DESIGN


configure()
app = run_standalone(plugin, design=_design, data_dir=DATA_FOLDER)

# A browser keeps a tab icon per address, also one it saved for another app on the
# same host and port. An address that follows the content makes it load this one.
_favicon = Path(__file__).parent.parent / "assets" / "favicon.ico"
# The link also covers a frontend_path, where the browser's own guess of /favicon.ico
# misses the icon.
app.head_components.append(
    rx.el.link(
        rel="icon",
        href=rx.config.get_config().prepend_frontend_path(
            f"/favicon.ico?v={sha256(_favicon.read_bytes()).hexdigest()[:8]}"
        ),
    )
)
