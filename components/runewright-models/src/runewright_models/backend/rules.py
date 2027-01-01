"""The rules for a model. They need no database."""

import re
from collections.abc import Collection
from typing import Final
from urllib.parse import urlsplit

from pydantic import SecretStr
from runewright.models import (
    PROVIDERS,
    ModelError,
    ModelSpec,
    Provider,
    account_of,
    connect,
    is_local,
    is_own_address,
    list_price,
)
from runewright.models.domain import PLACE

from runewright_models.backend.models import ModelEntry, Problem

LONGEST_NAME: Final = 80
LONGEST_PLACE: Final = {"address": 100, "resource": 64, "project": 30, "region": 30}
"""A run stores the service, the name and the place in 200 characters."""


def receiver(spec: ModelSpec, local_hosts: Collection[str]) -> str:
    """Return who gets the text, or nothing if it stays on the own computers."""
    provider = PROVIDERS[spec.provider]
    if is_local(spec, local_hosts):
        return ""
    if provider.cloud:
        return f"{provider.cloud} ({spec.resource or spec.region})"
    if spec.address and not is_own_address(spec.address, local_hosts):
        return urlsplit(spec.address).hostname or spec.address
    # Also a server on this computer that passes the text on to its own service
    return provider.label


def problems(entry: ModelEntry, local_hosts: Collection[str]) -> dict[str, Problem]:
    """Return what is wrong with each field."""
    provider = PROVIDERS.get(entry.provider)
    if provider is None:
        return {"provider": Problem.PROVIDER}
    found: dict[str, Problem] = {}
    if len(entry.title) > LONGEST_NAME:
        found["title"] = Problem.TITLE
    if provider.takes_account and entry.api_key and not _is_account(entry.api_key):
        found["api_key"] = Problem.ACCOUNT
    places = {
        name: problem
        for name in provider.place
        if (problem := _place(name, getattr(entry, name), local_hosts))
    }
    if places:  # Without a place, nobody can say more about the model.
        return found | places
    spec = entry.spec
    if not _has_name(spec, provider):
        found["model"] = Problem.NAME
    elif not (spec.price or list_price(spec.key) or is_local(spec, local_hosts)):
        found["price"] = Problem.PRICE
    return found


def _has_name(spec: ModelSpec, provider: Provider) -> bool:
    """Return whether the service can have a model with this name."""
    if not 0 < len(spec.model) <= LONGEST_NAME or len(spec.model.split()) > 1:
        return False
    # This sends nothing. A missing key is no problem of the name.
    key = None if provider.takes_account else SecretStr("none")
    try:
        connect(spec.model_copy(update={"api_key": key}))
    except ModelError:
        return False
    return True


def _is_account(key: SecretStr) -> bool:
    try:
        account_of(key.get_secret_value())
    except ModelError:
        return False
    return True


def _place(name: str, value: str, local_hosts: Collection[str]) -> Problem | None:
    if name == "address":
        return _address(value, local_hosts)
    is_name = value and re.fullmatch(PLACE, value) and len(value) <= LONGEST_PLACE[name]
    return None if is_name else Problem.PLACE


def _address(address: str, local_hosts: Collection[str]) -> Problem | None:
    try:
        parts = urlsplit(address)
        host, _ = parts.hostname, parts.port  # A wrong port only fails when it is read.
    except ValueError:
        return Problem.ADDRESS
    has_more = "@" in parts.netloc or parts.query or parts.fragment
    if parts.scheme not in {"http", "https"} or not host or has_more:
        return Problem.ADDRESS
    if len(address) > LONGEST_PLACE["address"]:
        return Problem.ADDRESS
    if parts.scheme == "http" and not is_own_address(address, local_hosts):
        return Problem.NOT_ENCRYPTED
    return None
