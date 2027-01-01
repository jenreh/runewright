"""Settings of Reflex for Runewright alone."""

from appkit_apps.standalone import reflex_config

from runewright_app.alone import configure
from runewright_app.plugin import plugin

configure()
config = reflex_config(
    plugin,
    app_module="runewright_app.main",
    default_color_mode="system",
    # Alembic manages the schema and appkit_commons opens the sessions. With an
    # address, Reflex compares models and database at the start and reports changes.
    db_url=None,
    async_db_url=None,
)
