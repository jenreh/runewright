import logging
from functools import lru_cache
from urllib.parse import urlsplit

from appkit_auth.configuration import PasskeyConfig
from appkit_commons.configuration.configuration import (
    ApplicationConfig,
    Configuration,
)
from appkit_commons.registry import service_registry
from appkit_user.configuration import AuthenticationConfiguration
from runewright_documents.configuration import DocumentsConfig
from runewright_runs.configuration import RunsConfig

logger = logging.getLogger(__name__)


class AppConfig(ApplicationConfig):
    authentication: AuthenticationConfiguration
    documents: DocumentsConfig = DocumentsConfig()
    runs: RunsConfig = RunsConfig()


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


@lru_cache(maxsize=1)
def configure() -> Configuration[AppConfig]:
    logger.debug("--- Configuring application settings ---")
    configuration = service_registry().configure(
        AppConfig,
        env_file="/.env",
    )
    enable_passkeys(configuration.app.authentication)
    return configuration
