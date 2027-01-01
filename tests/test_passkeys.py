"""Passkeys are on wherever the address of the app allows them."""

from unittest.mock import Mock

import pytest
from appkit_auth.configuration import PasskeyConfig, get_auth_config
from appkit_user.configuration import AuthenticationConfiguration

from runewright_app.alone import enable_passkeys


def _settings(**values: object) -> AuthenticationConfiguration:
    return AuthenticationConfiguration.model_validate(
        {"server_url": "http://localhost", "server_port": 8080, **values}
    )


def test_the_running_app_offers_passkeys() -> None:
    assert get_auth_config().passkeys is not None


@pytest.mark.parametrize(
    ("values", "rp_id"),
    [
        ({}, "localhost"),
        ({"server_url": "https://app.example.com"}, "app.example.com"),
        (
            {
                "server_url": "https://api.example.com",
                "frontend_url": "https://www.example.com",
            },
            "www.example.com",
        ),
    ],
)
def test_the_passkey_domain_follows_the_address_of_the_app(
    values: dict[str, str], rp_id: str
) -> None:
    settings = _settings(**values)

    enable_passkeys(settings)

    assert settings.passkeys is not None
    assert settings.passkeys.rp_id == rp_id


def test_configured_passkeys_stay_as_they_are() -> None:
    configured = PasskeyConfig(rp_id="example.com", rp_name="Example")
    settings = _settings(server_url="https://app.example.com", passkeys=configured)

    enable_passkeys(settings)

    assert settings.passkeys == configured


def test_an_address_without_https_has_no_passkeys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A mock, because other tests change the log settings of the whole process.
    warning = Mock()
    monkeypatch.setattr(enable_passkeys.__globals__["logger"], "warning", warning)
    settings = _settings(server_url="http://intranet.example")

    enable_passkeys(settings)

    assert settings.passkeys is None
    assert warning.call_args.args[0] == "Passkeys are off: %s"
