"""What the table of the page Models shows. All rules here need no database."""

from collections.abc import Iterable, Mapping
from decimal import Decimal

from runewright.base import DomainModel
from runewright.models import PROVIDERS
from runewright_ui.texts import text

from runewright_models.backend.models import LanguageModel


class Row(DomainModel):
    """A model in the table."""

    id: int
    title: str
    model: str
    service: str
    receiver: str
    price: str
    price_from: str = ""
    """Who has set the price, or nothing for a model that is free."""

    key: str
    is_key_missing: bool = False
    is_active: bool = True


def _dollars(amount: Decimal) -> str:
    """Return a price, which can be less than a cent."""
    whole, _, rest = f"{amount:,.4f}".partition(".")
    return f"${whole}.{rest.rstrip('0').ljust(2, '0')}"


def _price(model: LanguageModel) -> tuple[str, str]:
    if price := model.spec.price or (model.list_price if model.receiver else None):
        origin = "models.price.own" if model.spec.price else "models.price.list"
        return f"{_dollars(price.input)} / {_dollars(price.output)}", text(origin)
    return text("models.price.free"), ""


def _key(model: LanguageModel, environ: Mapping[str, str]) -> tuple[str, bool]:
    """Return where the key comes from, and whether it is missing."""
    provider = PROVIDERS[model.spec.provider]
    if model.has_key:
        return text("models.key.stored"), False
    if provider.takes_account:
        return text("models.key.sign_in"), False
    if not provider.variable:
        return text("models.key.not_needed"), False
    if environ.get(provider.variable):
        return provider.variable, False
    return text("models.key.missing", variable=provider.variable), True


def _row(model: LanguageModel, environ: Mapping[str, str]) -> Row:
    price, price_from = _price(model)
    key, is_key_missing = _key(model, environ)
    return Row(
        id=model.id,
        title=model.title,
        model=model.spec.model,
        service=PROVIDERS[model.spec.provider].label,
        receiver=model.receiver or text("models.receiver.own"),
        price=price,
        price_from=price_from,
        key=key,
        is_key_missing=is_key_missing,
        is_active=model.is_active,
    )


def rows(
    models: Iterable[LanguageModel], query: str, environ: Mapping[str, str]
) -> list[Row]:
    """Return the models that fit the filter.

    Args:
        models: All models.
        query: A part of any of their names.
        environ: The variables of the server, where a key can be.
    """
    asked = query.strip().casefold()
    shown = (_row(model, environ) for model in models)
    return [
        row
        for row in shown
        if asked in f"{row.title} {row.model} {row.service}".casefold()
    ]
