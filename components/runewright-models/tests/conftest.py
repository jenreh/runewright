"""The database, the people and the session of the tests, and the models."""

import pytest
from appkit_commons.database.configuration import DatabaseConfig
from appkit_commons.registry import service_registry
from cryptography.fernet import Fernet
from pydantic import SecretStr
from runewright_models import ModelService
from runewright_projects import Sessions

from tests.support.projects import (  # noqa: F401
    clock,
    database,
    new_project,
    projects,
    signed_in,
    users,
)


@pytest.fixture
def encryption(monkeypatch: pytest.MonkeyPatch) -> DatabaseConfig:
    """The settings with the key for encrypted columns."""
    settings = DatabaseConfig(
        encryption_key=SecretStr(Fernet.generate_key().decode()),
    )
    registered = service_registry()._instances  # noqa: SLF001
    monkeypatch.setitem(registered, DatabaseConfig, settings)
    return settings


@pytest.fixture
def models(
    database: Sessions,  # noqa: F811
    encryption: DatabaseConfig,
    monkeypatch: pytest.MonkeyPatch,
) -> ModelService:
    service = ModelService(local_hosts=["models.internal"], session=database)
    registered = service_registry()._instances  # noqa: SLF001
    monkeypatch.setitem(registered, ModelService, service)
    return service
