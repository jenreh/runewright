"""The route that returns the file of a document."""

from collections.abc import AsyncIterator, Callable

import pytest
from appkit_auth.fastapi import require_session
from appkit_commons.registry import service_registry
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from runewright_documents import DocumentFiles, DocumentService
from runewright_documents.api import router

from tests.support.documents import chunks, one_of_each
from tests.support.projects import EDITOR, OWNER, READER, STRANGER, FakeUsers


@pytest.fixture
def documents(database, tmp_path, monkeypatch) -> DocumentService:
    service = DocumentService(
        DocumentFiles(tmp_path / "kept", max_bytes=100_000), session=database
    )
    registered = service_registry()._instances  # noqa: SLF001
    monkeypatch.setitem(registered, DocumentService, service)
    return service


@pytest.fixture
async def addresses(documents, slug, tmp_path) -> dict[str, str]:
    """The addresses of one file of every type."""
    paths = one_of_each(tmp_path)
    sent = [(path.name, path.read_bytes()) for path in paths.values()]
    assert all(
        [o.problem is None async for o in documents.upload(EDITOR, slug, chunks(*sent))]
    )
    return {
        each.type: f"/api/projects/{slug}/documents/{each.id}/file"
        for each in await documents.all(READER, slug)
    }


@pytest.fixture
def api() -> FastAPI:
    api = FastAPI()
    api.include_router(router)
    return api


@pytest.fixture
async def client(api: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(api), base_url="http://test") as it:
        yield it


@pytest.fixture
def sign_in(api: FastAPI, users: FakeUsers) -> Callable[[int], None]:
    def _sign_in(user_id: int) -> None:
        api.dependency_overrides[require_session] = lambda: users.users[user_id]

    return _sign_in


async def test_a_member_gets_every_file(client, sign_in, addresses, tmp_path) -> None:
    sign_in(READER)
    paths = one_of_each(tmp_path)

    for type_, address in addresses.items():
        answer = await client.get(address)

        assert answer.status_code == 200, type_
        assert len(answer.content) == paths[type_].stat().st_size


async def test_a_browser_never_opens_a_file_as_a_page(
    client, sign_in, addresses
) -> None:
    """A web page of a customer could otherwise act as the signed-in person."""
    sign_in(READER)

    headers = (await client.get(addresses["html"])).headers

    assert headers["content-disposition"].startswith("attachment")
    assert headers["content-security-policy"] == "sandbox"
    assert headers["x-content-type-options"] == "nosniff"
    assert "private" in headers["cache-control"]


async def test_nobody_gets_a_file_without_a_session(client, addresses) -> None:
    assert (await client.get(addresses["pdf"])).status_code == 401


async def test_another_project_does_not_have_the_file(
    client, sign_in, addresses, projects, new_project
) -> None:
    other = await projects.create(OWNER, new_project("Fans"))
    sign_in(OWNER)

    answer = await client.get(addresses["pdf"].replace("pump-station", other))

    assert answer.status_code == 404


async def test_a_stranger_learns_nothing(client, sign_in, addresses) -> None:
    """The answer is the same as for a project that does not exist."""
    sign_in(STRANGER)

    refused = await client.get(addresses["pdf"])
    missing = await client.get("/api/projects/none/documents/1/file")

    assert refused.status_code == missing.status_code == 404
    assert refused.json() == missing.json()


async def test_a_file_that_the_disk_has_lost_is_missing(
    client, sign_in, addresses, tmp_path
) -> None:
    for path in (tmp_path / "kept").rglob("*.pdf"):
        path.unlink()
    sign_in(READER)

    assert (await client.get(addresses["pdf"])).status_code == 404
