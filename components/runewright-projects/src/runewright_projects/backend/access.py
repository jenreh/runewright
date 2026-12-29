"""Who may do what in a project."""

from sqlalchemy.ext.asyncio import AsyncSession

from runewright_projects.backend.entities import MemberEntity, ProjectEntity
from runewright_projects.backend.models import ProjectNotFoundError, Role
from runewright_projects.backend.repository import member_repo, project_repo


async def require_role(
    session: AsyncSession, user_id: int, slug: str, needed: Role = Role.READER
) -> tuple[ProjectEntity, MemberEntity]:
    """Return the project and the person in it, or raise ``ProjectNotFoundError``.

    Every service calls this before it reads or changes something in a project.
    """
    # Two owners who remove each other at the same time must wait for each other.
    project = await project_repo.find_by_slug(session, slug, lock=needed is Role.OWNER)
    if project:
        member = await member_repo.find_by_user(session, project.id, user_id)
        if member and Role(member.role).covers(needed):
            return project, member
    raise ProjectNotFoundError
