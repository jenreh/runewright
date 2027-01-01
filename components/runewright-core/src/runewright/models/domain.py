"""Models, their prices, and which of them run on an own computer."""

import re
from collections.abc import Collection
from decimal import Decimal
from typing import Annotated, Final, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, StringConstraints

from runewright.base import DomainModel

DEFAULT_MODEL = "anthropic:claude-haiku-5-5"
_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})
_MILLION: Final = 1_000_000

type Profile = Literal["cloud", "local"]

PLACE: Final = r"^[a-z0-9-]*$"
type PlaceName = Annotated[str, StringConstraints(pattern=PLACE)]
"""A part of the address of a cloud. No other sign is allowed, so it always stays one."""


class ModelError(Exception):
    """A model cannot be used or does not answer."""


class Price(DomainModel):
    """What a model costs, in dollars for one million tokens."""

    input: Decimal = Field(ge=0)
    output: Decimal = Field(ge=0)

    def of(self, input_tokens: int, output_tokens: int) -> Decimal:
        """Return the price of a call."""
        cost = self.input * input_tokens + self.output * output_tokens
        return cost / _MILLION


class ModelSpec(DomainModel):
    """Everything that is needed to ask a model."""

    provider: str
    """The service, one of ``PROVIDERS``."""

    model: str
    address: str = ""
    """Where the service is, if it has no fixed address."""

    resource: PlaceName = ""
    """The name of the resource on Azure."""

    project: PlaceName = ""
    """The id of the project on Google Cloud."""

    region: PlaceName = ""
    """The region on AWS or Google Cloud."""

    api_key: SecretStr | None = None
    price: Price | None = None
    """Without one, the list price counts."""

    @property
    def key(self) -> str:
        """The name of the model in runs and in the store of the answers."""
        parts = (self.address, self.resource, self.project, self.region)
        place = "/".join(filter(None, parts))
        return f"{self.provider}:{self.model}{'@' if place else ''}{place}"


def is_own_address(url: str, allowed_hosts: Collection[str]) -> bool:
    """Return whether an address is this computer or one of the allowed ones."""
    parts = urlsplit(url)
    hosts = _LOOPBACK | set(allowed_hosts)
    return parts.scheme in {"http", "https"} and parts.hostname in hosts


def runs_in_ollama_cloud(model: str) -> bool:
    """Return whether a local Ollama server passes the text on to ollama.com."""
    return re.search(r"[:-]cloud$", model) is not None


def check_local_model(model: str, url: str, allowed_hosts: Collection[str]) -> None:
    """Refuse a model that may send document text to a hosted service."""
    if not is_own_address(url, allowed_hosts):
        raise ModelError(f"{url} is not an allowed address for the local profile")
    if runs_in_ollama_cloud(model):
        raise ModelError(f"{model} runs in the cloud of Ollama, not on this computer")
