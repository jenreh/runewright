"""The form for a model: what it asks, and what a person has entered."""

from collections.abc import Mapping
from typing import Any, Final

from pydantic import SecretStr, ValidationError
from runewright.base import DomainModel
from runewright.models import PROVIDERS, Price
from runewright_ui.texts import text

from runewright_models.backend.models import (
    PLACES,
    LanguageModel,
    ModelEntry,
    ModelRefusedError,
    Problem,
)

_PRICES: Final = {"input": "input_price", "output": "output_price"}
"""The fields of ``Price``, and their names in the form."""


class Draft(DomainModel):
    """What the form shows when it opens. It never has the key."""

    title: str = ""
    provider: str = next(iter(PROVIDERS))
    model: str = ""
    address: str = ""
    resource: str = ""
    project: str = ""
    region: str = ""
    input_price: str = ""
    output_price: str = ""
    has_key: bool = False


class Service(DomainModel):
    """What the form asks for the chosen service."""

    choice: str = ""
    """The entry of the list that it belongs to."""

    hosts: list[dict[str, str]] = []
    """Where the models can run, if there is more than one place."""

    place: list[str] = []
    address: str = ""
    """The usual address, or nothing."""

    model_hint: str = ""
    key_hint: str = ""


def draft_of(model: LanguageModel) -> Draft:
    """Return what is stored for a model."""
    spec = model.spec
    names = ("provider", "model", *PLACES)
    prices = {
        field: f"{getattr(spec.price, name):f}" if spec.price else ""
        for name, field in _PRICES.items()
    }
    return Draft(
        title=model.own_title,
        has_key=model.has_key,
        **{name: getattr(spec, name) for name in names},
        **prices,
    )


def service_choices() -> list[dict[str, str]]:
    """Return the services for the list, without those of a cloud for a maker."""
    return [
        {"value": name, "label": provider.label}
        for name, provider in PROVIDERS.items()
        if not provider.maker
    ]


def service_of(name: str) -> Service:
    """Return what a service needs, and what happens without a key."""
    provider = PROVIDERS[name]
    key = "account" if provider.takes_account else "variable"
    choice = provider.maker or name
    hosts = [
        {"value": value, "label": each.cloud or each.label}
        for value, each in PROVIDERS.items()
        if choice in (value, each.maker)
    ]
    return Service(
        choice=choice,
        hosts=hosts if len(hosts) > 1 else [],
        place=list(provider.place),
        address=provider.address,
        model_hint=text("models.name_hint", example=provider.example),
        key_hint=(
            text(f"models.key_hint.{key}", variable=provider.variable)
            if provider.variable
            else text("models.key_hint.own")
        ),
    )


def problem_text(problem: Problem, provider: str) -> str:
    """Say how to correct a field."""
    known = PROVIDERS.get(provider)
    example = known.example if known else ""
    return text(f"models.problem.{problem}", example=example)


def read_form(form: Mapping[str, Any]) -> ModelEntry:
    """Return what was entered. Raise ``ModelRefusedError`` for half a price."""
    lines = {name: str(value or "").strip() for name, value in form.items()}
    names = ("title", "provider", "model", *PLACES)
    key = lines.get("api_key")
    return ModelEntry(
        api_key=SecretStr(key) if key else None,
        price=_read_price(lines),
        **{name: lines.get(name, "") for name in names},
    )


def _read_price(lines: Mapping[str, str]) -> Price | None:
    given = {name: lines.get(field, "") for name, field in _PRICES.items()}
    if not any(given.values()):
        return None
    try:
        return Price.model_validate(given)
    except ValidationError as error:
        wrong = {_PRICES[str(each["loc"][0])] for each in error.errors()}
        raise ModelRefusedError(dict.fromkeys(wrong, Problem.HALF_PRICE)) from None
