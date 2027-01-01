"""Bootstrap reads missing administrator secrets from the local environment."""

from contextlib import asynccontextmanager

import pytest
from appkit_commons.configuration.secret_provider import SecretNotFoundError
from dotenv import dotenv_values

from runewright_app import bootstrap_admin


@pytest.mark.parametrize("missing", ["run-admin-email", "run-admin-password", "both"])
async def test_bootstrap_uses_local_values_for_missing_secrets(
    tmp_path, monkeypatch, missing: str
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        'RUN_ADMIN_EMAIL=local@example.test\nRUN_ADMIN_PASSWORD="LocalPassword1!"\n'
    )
    values = dotenv_values(env_file)
    monkeypatch.delenv("run-admin-email", raising=False)
    monkeypatch.delenv("run-admin-password", raising=False)
    for name, value in values.items():
        assert value is not None
        monkeypatch.setenv(name, value)

    vault = {
        "run-admin-email": "vault@example.test",
        "run-admin-password": "VaultPassword1!",
    }

    def get_vault_secret(name: str) -> str:
        if missing in (name, "both"):
            raise SecretNotFoundError(name)
        return vault[name]

    class Session:
        admin = None

        async def execute(self, query):
            class Result:
                def first(self):
                    return None

            return Result()

        def add(self, admin):
            self.admin = admin

    session = Session()

    @asynccontextmanager
    async def open_session():
        yield session

    monkeypatch.setattr(bootstrap_admin, "get_secret", get_vault_secret)
    monkeypatch.setattr(bootstrap_admin, "get_asyncdb_session", open_session)

    assert await bootstrap_admin.bootstrap_admin()
    assert session.admin is not None
    assert session.admin.email == (
        "local@example.test"
        if missing in ("run-admin-email", "both")
        else "vault@example.test"
    )
    expected_password = (
        "LocalPassword1!"
        if missing in ("run-admin-password", "both")
        else "VaultPassword1!"
    )
    assert session.admin.check_password(expected_password)
