"""The models that an administrator sets, and who can use which of them."""

from collections.abc import Collection
from typing import Final

from appkit_commons.database.entities import get_cipher_key
from appkit_commons.database.session import get_asyncdb_session
from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr
from runewright.models import (
    ModelError,
    ModelSpec,
    Price,
    is_own_address,
    list_price,
)
from runewright_projects import Sessions
from runewright_ui.texts import text
from sqlalchemy.exc import IntegrityError

from runewright_models.backend.entities import LanguageModelEntity
from runewright_models.backend.models import (
    PLACES,
    LanguageModel,
    ModelEntry,
    ModelRefusedError,
    Problem,
)
from runewright_models.backend.ollama import installed_models
from runewright_models.backend.repository import model_repo
from runewright_models.backend.rules import problems, receiver
from runewright_models.backend.words import model_label

_KEY_BELONGS_TO: Final = ("provider", "address", "resource")
"""With another value, the key would go to somebody else. So it has to be entered again."""


class ModelService:
    """The models of the app.

    ``all``, ``save``, ``switch`` and ``delete`` are for administrators. The events of
    the page check this, because this service does not know the accounts.
    """

    def __init__(
        self,
        *,
        local_hosts: Collection[str] = (),
        session: Sessions = get_asyncdb_session,
    ) -> None:
        """Connect the service.

        Args:
            local_hosts: Computers besides this one that may get the text of a local
                project.
            session: Opens a session of the database.
        """
        self._local_hosts = tuple(local_hosts)
        self._session = session

    # ── For runs ────────────────────────────────────────────────────────

    async def offered(self, profile: str) -> list[LanguageModel]:
        """Return the models that a project with this profile can use."""
        return [
            each
            for each in await self.all()
            if each.is_active and (profile == "cloud" or not each.receiver)
        ]

    async def titles(self) -> dict[str, str]:
        """Return what each model is called."""
        return {each.key: each.title for each in await self.all()}

    async def find(self, key: str, profile: str) -> ModelSpec:
        """Return a model with the key of its service.

        Raise ``ModelError`` if the project cannot use it, or cannot use it any more.
        """
        async with self._session() as session:
            rows = await model_repo.find_all(session)
            row = next((r for r in rows if r.is_active and _spec(r).key == key), None)
            if row is None:
                raise ModelError(text("models.gone", model=model_label(key)))
            spec = _spec(row)
            if profile != "cloud" and (gets_it := receiver(spec, self._local_hosts)):
                raise ModelError(
                    text("models.not_local", model=spec.model, receiver=gets_it)
                )
            try:
                api_key = await model_repo.find_key(session, row.id)
            except InvalidToken, ValueError:
                raise ModelError(text("models.lost_key", model=spec.model)) from None
        secret = SecretStr(api_key) if api_key else None
        return spec.model_copy(update={"api_key": secret})

    # ── For administrators ──────────────────────────────────────────────

    async def all(self) -> list[LanguageModel]:
        """Return all models by their titles."""
        async with self._session() as session:
            rows = await model_repo.find_all(session)
        return sorted(map(self._show, rows), key=lambda each: each.title.casefold())

    async def save(self, entry: ModelEntry, model_id: int | None = None) -> int:
        """Add a model, or change the one with this id.

        Raise ``ModelRefusedError`` if a run could not work with it.
        """
        found = problems(entry, self._local_hosts)
        # An error of the database would have the key in its text.
        if entry.api_key and not _can_encrypt():
            found["api_key"] = Problem.ENCRYPTION
        if found:
            raise ModelRefusedError(found)
        spec = entry.spec
        async with self._session() as session:
            row = (
                await model_repo.find_by_id(session, model_id)
                if model_id
                else LanguageModelEntity()
            )
            if row is None:
                raise ModelRefusedError({"model": Problem.GONE})
            if spec.api_key:
                row.api_key = spec.api_key.get_secret_value()
            elif any(getattr(row, n) != getattr(spec, n) for n in _KEY_BELONGS_TO):
                row.api_key = None
            row.title = entry.title
            for name in ("provider", "model", *PLACES):
                setattr(row, name, getattr(spec, name))
            row.input_price = float(spec.price.input) if spec.price else None
            row.output_price = float(spec.price.output) if spec.price else None
            try:
                await model_repo.save(session, row)
            except IntegrityError:
                raise ModelRefusedError({"model": Problem.KNOWN}) from None
            return row.id

    async def switch(self, model_id: int, *, is_active: bool) -> None:
        """Offer a model for new runs, or stop offering it."""
        async with self._session() as session:
            if row := await model_repo.find_by_id(session, model_id):
                row.is_active = is_active

    async def installed(self, address: str) -> list[str]:
        """Return the models that an own Ollama server has, or nothing."""
        if not is_own_address(address, self._local_hosts):
            return []
        return await installed_models(address)

    async def delete(self, model_id: int) -> None:
        """Delete a model and its key. Runs that are done keep their results."""
        async with self._session() as session:
            await model_repo.delete_by_id(session, model_id)

    def _show(self, row: LanguageModelEntity) -> LanguageModel:
        spec = _spec(row)
        return LanguageModel(
            id=row.id,
            spec=spec,
            title=row.title or model_label(row.model),
            own_title=row.title,
            receiver=receiver(spec, self._local_hosts),
            has_key=row.has_key,
            list_price=list_price(spec.key),
            is_active=row.is_active,
        )


def _spec(row: LanguageModelEntity) -> ModelSpec:
    """Return the model without its key."""
    price = None
    if row.input_price is not None and row.output_price is not None:
        price = Price.model_validate(
            {"input": row.input_price, "output": row.output_price}
        )
    place = {name: getattr(row, name) for name in PLACES}
    return ModelSpec(provider=row.provider, model=row.model, price=price, **place)


def _can_encrypt() -> bool:
    try:
        Fernet(get_cipher_key())
    except ValueError:
        return False
    return True
