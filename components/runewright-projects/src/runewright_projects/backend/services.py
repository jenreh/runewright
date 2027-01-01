"""What a person can do with projects."""

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from contextlib import AbstractAsyncContextManager, suppress
from datetime import UTC, datetime, timedelta
from typing import Final, Protocol

from appkit_auth.users import User, UserNotFoundError
from appkit_auth.wiring import get_user_service
from appkit_commons.database.session import get_asyncdb_session
from sqlalchemy.ext.asyncio import AsyncSession

from runewright_projects.backend.access import require_role
from runewright_projects.backend.entities import MemberEntity, ProjectEntity
from runewright_projects.backend.models import (
    Member,
    NewProject,
    Project,
    ProjectRefusedError,
    Refusal,
    Role,
    Visitor,
    free_slug,
)
from runewright_projects.backend.repository import member_repo, project_repo

STAYS_HERE: Final = timedelta(seconds=60)
"""A person who has not reported for this time is no longer shown."""

type Sessions = Callable[[], AbstractAsyncContextManager[AsyncSession]]
type CountDocuments = Callable[
    [AsyncSession, Iterable[int]], Awaitable[dict[int, tuple[int, int]]]
]
"""Returns the number of documents and pages for the ids of projects."""


class Users(Protocol):
    """The part of ``UserService`` that finds the accounts of the members."""

    async def get(self, user_id: int) -> User: ...
    async def find_by_email(self, email: str) -> User | None: ...


async def _no_documents(
    _: AsyncSession, __: Iterable[int]
) -> dict[int, tuple[int, int]]:
    return {}


class ProjectService:
    """Projects, their members and who is here.

    Each method gets the signed-in person first and checks their role itself, so a
    page cannot forget it. It raises ``ProjectNotFoundError`` if the role is missing.
    """

    def __init__(
        self,
        session: Sessions = get_asyncdb_session,
        users: Callable[[], Users] = get_user_service,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        before_delete: Callable[[int], None] = lambda _: None,
        count_documents: CountDocuments = _no_documents,
    ) -> None:
        """Connect the service.

        Args:
            session: Opens a session of the database.
            users: Returns the service with the accounts.
            clock: Returns the time.
            before_delete: Removes what the project with this id has outside of the
                database. If it fails, the project stays.
            count_documents: Says how much is in the projects. The package with the
                documents knows it, and this one does not know that package.
        """
        self._session = session
        self._users = users
        self._clock = clock
        self._before_delete = before_delete
        self._count_documents = count_documents

    async def mine(self, user_id: int) -> list[Project]:
        """Return the projects of a person. The one that was open last is first."""
        async with self._session() as session:
            rows = await project_repo.find_by_user(session, user_id)
            return await self._projects(session, rows)

    async def team(self, user_id: int) -> list[Member]:
        """Return the members of all projects of a person."""
        since = self._clock() - STAYS_HERE
        async with self._session() as session:
            rows = await member_repo.find_team(session, user_id, since)
        accounts = await self._accounts({member.user_id for _, member, _ in rows})
        return [
            Member(
                project=slug,
                user_id=member.user_id,
                name=account.name or account.email,
                email=account.email,
                role=Role(member.role),
                # SQLite gives back a time without its zone, which is UTC.
                joined=member.created.replace(tzinfo=member.created.tzinfo or UTC),
                open_page=open_page,
            )
            for slug, member, open_page in rows
            if (account := accounts.get(member.user_id))
        ]

    async def open(self, user_id: int, slug: str) -> Project:
        """Return one project."""
        async with self._session() as session:
            found = await require_role(session, user_id, slug)
            [project] = await self._projects(session, [found])
        return project

    async def create(self, user_id: int, new: NewProject) -> str:
        """Create a project that the person owns, and return its address."""
        async with self._session() as session:
            slug = free_slug(new.name, await project_repo.find_slugs(session))
            project = await project_repo.create(
                session, ProjectEntity(slug=slug, **new.model_dump())
            )
            await _join(session, project, user_id, Role.OWNER)
        return slug

    async def invite(self, user_id: int, slug: str, email: str, role: Role) -> None:
        """Add the account with this email address. Only for owners."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.OWNER)
            # After the check, so that only owners learn who has an account
            account = await self._users().find_by_email(email.strip())
            if account is None or not account.is_active:
                raise ProjectRefusedError(Refusal.UNKNOWN_PERSON)
            if await member_repo.find_by_user(session, project.id, account.user_id):
                raise ProjectRefusedError(Refusal.ALREADY_MEMBER)
            await _join(session, project, account.user_id, role)

    async def set_role(
        self, user_id: int, slug: str, member_id: int, role: Role
    ) -> None:
        """Give a member another role. Only for owners."""
        async with self._session() as session:
            member = await _managed(session, user_id, slug, member_id)
            if role != Role.OWNER:
                await _keep_an_owner(session, member)
            member.role = Role(role)

    async def remove_member(self, user_id: int, slug: str, member_id: int) -> None:
        """Take a member out of a project. Only for owners."""
        async with self._session() as session:
            member = await _managed(session, user_id, slug, member_id)
            await _keep_an_owner(session, member)
            await member_repo.delete(session, member)

    async def delete(self, user_id: int, slug: str, name: str) -> None:
        """Delete a project whose *name* the person has typed. Only for owners."""
        async with self._session() as session:
            project, _ = await require_role(session, user_id, slug, Role.OWNER)
            if name.strip() != project.name:
                raise ProjectRefusedError(Refusal.WRONG_NAME)
            await member_repo.delete_by_project(session, project.id)
            await project_repo.delete(session, project)
            self._before_delete(project.id)

    async def arrive(self, user_id: int, slug: str, page: str) -> list[Visitor]:
        """Note that a person has this page open, and return everyone who is here."""
        now = self._clock()
        async with self._session() as session:
            project, member = await require_role(session, user_id, slug)
            member.page, member.seen_at = page, now
            await session.flush()
            here = await member_repo.find_here(session, project.id, now - STAYS_HERE)
        accounts = await self._accounts({member.user_id for member in here})
        return [
            Visitor(
                user_id=account.user_id,
                name=account.name or account.email,
                page=member.page or "",
            )
            for member in here
            if (account := accounts.get(member.user_id))
        ]

    async def names(self, user_ids: Iterable[int]) -> dict[int, str]:
        """Return the names of people for another package that has their ids.

        An account that was deleted has none.
        """
        accounts = await self._accounts(set(user_ids))
        return {id_: each.name or each.email for id_, each in accounts.items()}

    async def _projects(
        self, session: AsyncSession, rows: list[tuple[ProjectEntity, MemberEntity]]
    ) -> list[Project]:
        counts = await self._count_documents(session, [row.id for row, _ in rows])
        return [
            Project(
                **project.to_dict(),
                role=Role(member.role),
                documents=documents,
                pages=pages,
            )
            for project, member in rows
            for documents, pages in [counts.get(project.id, (0, 0))]
        ]

    async def _accounts(self, user_ids: set[int]) -> dict[int, User]:
        """Return the accounts that still exist."""

        async def find(user_id: int) -> User | None:
            with suppress(UserNotFoundError):
                return await self._users().get(user_id)
            return None

        found = await asyncio.gather(*map(find, user_ids))
        return {account.user_id: account for account in found if account}


async def _join(
    session: AsyncSession, project: ProjectEntity, user_id: int, role: Role
) -> None:
    await member_repo.create(
        session, MemberEntity(project_id=project.id, user_id=user_id, role=Role(role))
    )


async def _managed(
    session: AsyncSession, user_id: int, slug: str, member_id: int
) -> MemberEntity:
    """Return the member that an owner wants to change."""
    project, _ = await require_role(session, user_id, slug, Role.OWNER)
    member = await member_repo.find_by_user(session, project.id, member_id)
    if member is None:
        raise ProjectRefusedError(Refusal.UNKNOWN_PERSON)
    return member


async def _keep_an_owner(session: AsyncSession, leaving: MemberEntity) -> None:
    """Refuse to change the last owner of a project."""
    if (
        leaving.role == Role.OWNER
        and await member_repo.count_owners(session, leaving.project_id) == 1
    ):
        raise ProjectRefusedError(Refusal.LAST_OWNER)
