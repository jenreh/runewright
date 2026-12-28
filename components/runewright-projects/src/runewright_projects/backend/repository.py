"""Queries for projects and their members."""

from datetime import datetime

from appkit_commons.database.base_repository import BaseRepository
from sqlalchemy import case, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_projects.backend.entities import MemberEntity, ProjectEntity
from runewright_projects.backend.models import Role


class ProjectRepository(BaseRepository[ProjectEntity, AsyncSession]):
    """Projects by their address or their members."""

    @property
    def model_class(self) -> type[ProjectEntity]:
        return ProjectEntity

    async def find_by_slug(
        self, session: AsyncSession, slug: str, *, lock: bool = False
    ) -> ProjectEntity | None:
        """Return the project with this address. *lock* lets others wait for it."""
        query = select(ProjectEntity).where(ProjectEntity.slug == slug)
        return await session.scalar(query.with_for_update() if lock else query)

    async def find_slugs(self, session: AsyncSession) -> set[str]:
        """Return the addresses that are taken."""
        return set(await session.scalars(select(ProjectEntity.slug)))

    async def find_by_user(
        self, session: AsyncSession, user_id: int
    ) -> list[tuple[ProjectEntity, MemberEntity]]:
        """Return the projects of a person. The one that was open last is first."""
        query = (
            select(ProjectEntity, MemberEntity)
            .join(MemberEntity, MemberEntity.project_id == ProjectEntity.id)
            .where(MemberEntity.user_id == user_id)
            .order_by(MemberEntity.seen_at.desc().nulls_last(), ProjectEntity.id.desc())
        )
        return [(row[0], row[1]) for row in await session.execute(query)]


class MemberRepository(BaseRepository[MemberEntity, AsyncSession]):
    """The people in the projects."""

    @property
    def model_class(self) -> type[MemberEntity]:
        return MemberEntity

    async def find_by_user(
        self, session: AsyncSession, project_id: int, user_id: int
    ) -> MemberEntity | None:
        """Return a person in a project."""
        return await session.scalar(
            select(MemberEntity).where(
                MemberEntity.project_id == project_id, MemberEntity.user_id == user_id
            )
        )

    async def find_team(
        self, session: AsyncSession, user_id: int, since: datetime
    ) -> list[tuple[str, MemberEntity, str]]:
        """Return the members of all projects of a person.

        Each one has the address of the project before it. After it comes the page
        that the member has had open *since* then.
        """
        my_projects = select(MemberEntity.project_id).where(
            MemberEntity.user_id == user_id
        )
        open_page = case((MemberEntity.seen_at > since, MemberEntity.page), else_="")
        query = (
            select(ProjectEntity.slug, MemberEntity, open_page)
            .join(MemberEntity, MemberEntity.project_id == ProjectEntity.id)
            .where(ProjectEntity.id.in_(my_projects))
            .order_by(ProjectEntity.name, MemberEntity.id)
        )
        return [(row[0], row[1], row[2]) for row in await session.execute(query)]

    async def find_here(
        self, session: AsyncSession, project_id: int, since: datetime
    ) -> list[MemberEntity]:
        """Return who has had the project open *since* then."""
        query = (
            select(MemberEntity)
            .where(MemberEntity.project_id == project_id, MemberEntity.seen_at > since)
            .order_by(MemberEntity.id)
        )
        return list(await session.scalars(query))

    async def count_owners(self, session: AsyncSession, project_id: int) -> int:
        """Return how many owners a project has."""
        query = select(func.count()).where(
            MemberEntity.project_id == project_id, MemberEntity.role == Role.OWNER
        )
        return await session.scalar(query) or 0

    async def delete_by_project(self, session: AsyncSession, project_id: int) -> None:
        """Take everybody out of a project."""
        await session.execute(
            delete(MemberEntity).where(MemberEntity.project_id == project_id)
        )


project_repo = ProjectRepository()
member_repo = MemberRepository()
