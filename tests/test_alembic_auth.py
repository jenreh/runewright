"""The project migration history must not recreate AppKit-owned tables."""

import sys
from types import ModuleType, SimpleNamespace

from alembic.config import Config
from pydantic import SecretStr

from alembic import command


def test_project_upgrade_does_not_create_appkit_auth_tables(
    monkeypatch, capsys
) -> None:
    app = ModuleType("app")
    app.configuration = SimpleNamespace(
        app=SimpleNamespace(
            database=SimpleNamespace(
                url="postgresql://localhost/test",
                encryption_key=SecretStr("test-key"),
            )
        )
    )
    monkeypatch.setitem(sys.modules, "app", app)

    command.upgrade(Config("alembic.ini"), "head", sql=True)

    assert "CREATE TABLE auth_users" not in capsys.readouterr().out
