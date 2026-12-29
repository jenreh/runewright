"""Projects in an empty database in memory, with four invented people."""

from collections.abc import AsyncGenerator, AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from inspect import isasyncgen, isawaitable

import pytest
import reflex as rx
from appkit_auth.sessions import SessionStatus, SessionValidationResult
from appkit_auth.users import User, UserNotFoundError
from appkit_commons.database.entities import Base
from appkit_commons.registry import service_registry
from appkit_user.authentication import decorators
from reflex.event import EventSpec
from runewright_projects import NewProject, ProjectService, Role, Sessions
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

OWNER, EDITOR, READER, STRANGER = 1, 2, 3, 4


class FakeUsers:
    """The accounts of the app, as ``UserService`` returns them."""

    def __init__(self) -> None:
        names = {OWNER: "Jo F.", EDITOR: "Lena K.", READER: "Aiko R.", STRANGER: "Tom"}
        self.users = {
            id_: User(user_id=id_, name=name, email=f"{id_}@x.test", is_verified=True)
            for id_, name in names.items()
        }

    async def get(self, user_id: int) -> User:
        if user_id not in self.users:
            raise UserNotFoundError(user_id)
        return self.users[user_id]

    async def find_by_email(self, email: str) -> User | None:
        return next((u for u in self.users.values() if u.email == email), None)


class Clock:
    def __init__(self) -> None:
        self.time = datetime(2026, 12, 28, 12, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.time

    def forward(self, seconds: int) -> None:
        self.time += timedelta(seconds=seconds)


@pytest.fixture
def users() -> FakeUsers:
    return FakeUsers()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@asynccontextmanager
async def open_database(engine: AsyncEngine) -> AsyncGenerator[Sessions]:
    """Create the tables of all packages that a test imports."""
    ours = [
        table
        for name, table in Base.metadata.tables.items()
        if name.startswith(("project", "document", "run", "language_model"))
    ]
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all, tables=ours)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    @asynccontextmanager
    async def session() -> AsyncGenerator[AsyncSession]:
        async with factory.begin() as opened:
            yield opened

    yield session
    await engine.dispose()


@pytest.fixture
async def database() -> AsyncIterator[Sessions]:
    """An empty database in memory. All sessions share its only connection."""
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with open_database(engine) as sessions:
        yield sessions


@pytest.fixture
def projects(database: Sessions, users: FakeUsers, clock: Clock) -> ProjectService:
    return ProjectService(session=database, users=lambda: users, clock=clock)


@pytest.fixture
def new_project() -> Callable[..., NewProject]:
    def _new(name: str = "Pump station", **values: object) -> NewProject:
        return NewProject.model_validate(
            {
                "name": name,
                "questions": [f"Which machines stand in room {n}?" for n in range(5)],
                "languages": ["en"],
                "profile": "local",
                **values,
            }
        )

    return _new


@pytest.fixture
async def slug(projects: ProjectService, new_project: Callable[..., NewProject]) -> str:
    """A project with an owner, an editor and a reader."""
    slug = await projects.create(OWNER, new_project())
    await projects.invite(OWNER, slug, "2@x.test", Role.EDITOR)
    await projects.invite(OWNER, slug, "3@x.test", Role.READER)
    return slug


class SignedIn:
    """Stands for the session in the database. ``user_id`` 0 is nobody."""

    def __init__(self, users: FakeUsers) -> None:
        self.users = users
        self.user_id = OWNER

    async def validate(self, *_: object) -> SessionValidationResult:
        if not self.user_id:
            return SessionValidationResult(SessionStatus.ABSENT)
        user = self.users.users[self.user_id]
        return SessionValidationResult(SessionStatus.VALID, user)


@pytest.fixture
def signed_in(
    users: FakeUsers, projects: ProjectService, monkeypatch: pytest.MonkeyPatch
) -> SignedIn:
    """Let the events run as this person, with the projects of the test."""
    signed_in = SignedIn(users)
    monkeypatch.setattr(decorators, "_VALIDATOR", signed_in)
    registered = service_registry()._instances  # noqa: SLF001
    monkeypatch.setitem(registered, ProjectService, projects)
    return signed_in


async def run(state: rx.State, name: str, *args: object) -> list[object]:
    """Run an event with its guard, and return the events that it sends."""
    result = type(state).event_handlers[name].fn(state, *args)
    if isasyncgen(result):
        return [event async for event in result if event is not None]
    # An event that is sent back can be awaited too, but only inside of the app.
    if isawaitable(result) and not isinstance(result, EventSpec):
        result = await result
    return [] if result is None else [result]
