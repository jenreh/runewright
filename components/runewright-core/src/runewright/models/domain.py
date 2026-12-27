"""The two profiles of the concept and the addresses of local models."""

from collections.abc import Collection
from typing import Literal
from urllib.parse import urlsplit

DEFAULT_MODEL = "anthropic:claude-haiku-5-5"
_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})

type Profile = Literal["cloud", "local"]


class ModelError(Exception):
    """A model cannot be used or does not answer."""


def check_local_address(url: str, allowed_hosts: Collection[str]) -> None:
    """Refuse an address that may send document text to a hosted model."""
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or parts.hostname not in (
        _LOOPBACK | set(allowed_hosts)
    ):
        raise ModelError(f"{url} is not an allowed address for the local profile")
