"""Creates or upgrades the tables of Runewright if it runs alone.

Start it with ``task db:upgrade``. In appkit-host the host does this.
"""

from typing import Final

from appkit_apps.standalone import migrate_standalone
from appkit_commons.database.configuration import DatabaseConfig
from appkit_commons.registry import service_registry
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.pool import NullPool

from runewright_app.plugin import plugin
from runewright_app.roles import PROJECT_MANAGER_ROLE

_OLD_NAME: Final = "project_manager"
"""The name of the role before Runewright was a plugin."""


def rename_role(engine: Engine) -> None:
    """Let the people keep the role that has a new name."""
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE auth_users SET roles = array_replace(roles, :old, :new) "
                "WHERE :old = ANY(roles)"
            ),
            {"old": _OLD_NAME, "new": PROJECT_MANAGER_ROLE.name},
        )


if __name__ == "__main__":
    migrate_standalone(plugin)
    url = service_registry().get(DatabaseConfig).url
    rename_role(create_engine(url, poolclass=NullPool, hide_parameters=True))
