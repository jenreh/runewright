"""Queries for models."""

from appkit_commons.database.base_repository import BaseRepository
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_models.backend.entities import LanguageModelEntity


class LanguageModelRepository(BaseRepository[LanguageModelEntity, AsyncSession]):
    """The models of the app."""

    @property
    def model_class(self) -> type[LanguageModelEntity]:
        return LanguageModelEntity

    async def find_key(self, session: AsyncSession, model_id: int) -> str | None:
        """Return the key of the service, decrypted."""
        query = select(LanguageModelEntity.api_key).where(
            LanguageModelEntity.id == model_id
        )
        return await session.scalar(query)


model_repo = LanguageModelRepository()
