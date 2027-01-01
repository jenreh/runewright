"""Roles of Runewright. All names start with its slug, as appkit-host asks for."""

from typing import Final

from appkit_auth.access import RoleDefinition

ACCESS_ROLE: Final = RoleDefinition(
    name="runewright_user",
    label="Runewright",
    description="Zugriff auf Runewright in einem Host mit mehreren Apps",
)

PROJECT_MANAGER_ROLE: Final = RoleDefinition(
    name="runewright_project_manager",
    label="Projektmanager",
    description="Berechtigung für den Projektmanager",
)

ALL_ROLES: Final = (ACCESS_ROLE, PROJECT_MANAGER_ROLE)
