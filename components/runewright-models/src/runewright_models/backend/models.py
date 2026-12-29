"""What an administrator enters for a model, and what other people see of it."""

from collections.abc import Mapping
from enum import StrEnum
from typing import Annotated, Final

from pydantic import SecretStr, StringConstraints
from runewright.base import DomainModel
from runewright.models import PROVIDERS, ModelSpec, Price

PLACES: Final = ("address", "resource", "project", "region")
"""The fields that say where a service is."""

type Line = Annotated[str, StringConstraints(strip_whitespace=True)]
type Name = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True)]


class ModelEntry(DomainModel):
    """What an administrator enters."""

    title: Line = ""
    """Without one, the name of the model is shown."""

    provider: str
    model: Line
    address: Line = ""
    resource: Name = ""
    project: Name = ""
    region: Name = ""
    api_key: SecretStr | None = None
    """Nothing keeps the key that is stored already."""

    price: Price | None = None

    @property
    def spec(self) -> ModelSpec:
        """The model as the core knows it. A place that the service has not is empty."""
        place = {name: getattr(self, name) for name in PROVIDERS[self.provider].place}
        if "address" in place:
            place["address"] = place["address"].rstrip("/")
        return ModelSpec(
            provider=self.provider,
            model=self.model,
            api_key=self.api_key,
            price=self.price,
            **place,
        )


class LanguageModel(DomainModel):
    """A model, as the pages show it. The key of its service is never part of it."""

    id: int
    spec: ModelSpec
    """The model without its key."""

    title: str
    own_title: str = ""
    """What an administrator has entered, or nothing."""

    receiver: str = ""
    """Who gets the text of the documents. Empty if it stays on the own computers."""

    has_key: bool = False
    list_price: Price | None = None
    is_active: bool = True

    @property
    def key(self) -> str:
        """The name of the model in the runs."""
        return self.spec.key


class Problem(StrEnum):
    """What is wrong with a field."""

    TITLE = "title"
    PROVIDER = "provider"
    NAME = "name"
    ADDRESS = "address"
    NOT_ENCRYPTED = "not_encrypted"
    PLACE = "place"
    ACCOUNT = "account"
    PRICE = "price"
    HALF_PRICE = "half_price"
    ENCRYPTION = "encryption"
    KNOWN = "known"
    GONE = "gone"


class ModelRefusedError(Exception):
    """A model cannot be saved like this. ``problems`` has the fields."""

    def __init__(self, problems: Mapping[str, Problem]) -> None:
        super().__init__(", ".join(problems.values()))
        self.problems = dict(problems)
