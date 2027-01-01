"""The settings of Runewright if it runs as its own server."""

import logging
from pathlib import Path
from typing import Final
from urllib.parse import urlsplit

from appkit_apps.standalone import configure_standalone
from appkit_auth.configuration import PasskeyConfig
from appkit_commons.registry import service_registry
from appkit_user.configuration import AuthenticationConfiguration

from runewright_app.configuration import RunewrightConfig
from runewright_app.plugin import plugin

logger = logging.getLogger(__name__)

DATA_FOLDER: Final = Path(".runewright")


def enable_passkeys(authentication: AuthenticationConfiguration) -> None:
    """Turn passkeys on for the host of the app, unless the settings name one.

    A passkey is bound to this host, so it stops working if the app moves.
    Browsers only allow passkeys with HTTPS, or HTTP on localhost.
    """
    if authentication.passkeys is not None:
        return
    url = authentication.frontend_url or authentication.public_origin
    try:
        passkeys = PasskeyConfig(
            rp_id=urlsplit(url).hostname or "", rp_name="Runewright"
        )
        passkeys.allowed_origins(url)
    except ValueError as error:
        logger.warning("Passkeys are off: %s", error)
        return
    authentication.passkeys = passkeys


def configure() -> RunewrightConfig:
    """Load the settings of the server and return those of Runewright."""
    enable_passkeys(configure_standalone(plugin).app.authentication)
    return service_registry().get(RunewrightConfig).below(DATA_FOLDER)
