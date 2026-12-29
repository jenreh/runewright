"""The table of the models."""

from appkit_commons.database.entities import Base, EncryptedString, Entity
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, column_property, mapped_column

from runewright_models.backend.models import PLACES


class LanguageModelEntity(Entity, Base):
    """A model that an administrator has set. The app itself never adds one."""

    __tablename__ = "language_models"
    __table_args__ = (UniqueConstraint("provider", "model", *PLACES),)

    title: Mapped[str] = mapped_column(String(80), default="")
    provider: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(80))

    # Where the service is. Each service uses one or two of them.
    address: Mapped[str] = mapped_column(String(100), default="")
    resource: Mapped[str] = mapped_column(String(64), default="")
    project: Mapped[str] = mapped_column(String(30), default="")
    region: Mapped[str] = mapped_column(String(30), default="")

    # Deferred: only the program that asks the model reads the key.
    api_key: Mapped[str | None] = mapped_column(EncryptedString, deferred=True)
    has_key: Mapped[bool] = column_property(api_key.is_not(None))

    input_price: Mapped[float | None]
    output_price: Mapped[float | None]
    """In dollars for one million tokens. Without them, the list price counts."""

    is_active: Mapped[bool] = mapped_column(default=True)
