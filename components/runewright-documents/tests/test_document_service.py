"""What a person can do with the documents of a project."""

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from runewright_documents import document_repo
from runewright_documents.backend.models import (
    DocumentNotFoundError,
    DocumentStatus,
    DocumentType,
    Found,
    ReadingProblem,
    UploadProblem,
)
from runewright_documents.backend.reader import ReadingFailedError
from runewright_projects import ProjectNotFoundError, ProjectService

from tests.support.documents import PUMP, PUMPE, chunks, one_of_each, pdf
from tests.support.projects import EDITOR, OWNER, READER, STRANGER


async def _upload(documents, slug, *files, user=EDITOR) -> list[UploadProblem | None]:
    return [
        outcome.problem
        async for outcome in documents.upload(user, slug, chunks(*files))
    ]


async def _add(documents, slug, path: Path) -> int:
    """Upload a file and return the id of its document."""
    assert await _upload(documents, slug, (path.name, path.read_bytes())) == [None]
    return (await documents.all(READER, slug))[-1].id


def _kept(files) -> list[Path]:
    return [path for path in files.folder.rglob("*") if path.is_file()]


async def test_one_file_of_every_type_is_taken(documents, slug, tmp_path) -> None:
    files = one_of_each(tmp_path)
    sent = [(path.name, path.read_bytes()) for path in files.values()]

    assert await _upload(documents, slug, *sent) == [None] * len(DocumentType)

    listed = await documents.all(READER, slug)
    assert {each.name: each.type for each in listed} == {
        path.name: type_ for type_, path in files.items()
    }
    assert {each.status for each in listed} == {DocumentStatus.WAITING}
    assert [each.size for each in listed] == [len(content) for _, content in sent]


async def test_a_program_with_another_ending_is_refused(documents, files, slug) -> None:
    program = ("manual.pdf", b"MZ\x90\x00 a program")

    assert await _upload(documents, slug, program) == [UploadProblem.UNKNOWN_TYPE]
    assert await documents.all(READER, slug) == []
    assert _kept(files) == []


async def test_a_file_that_is_too_large_is_refused(documents, files, slug) -> None:
    large = ("table.csv", b"a;b\n" * 20_000)
    small = ("small.csv", b"a;b\n")

    assert await _upload(documents, slug, large, small) == [
        UploadProblem.TOO_LARGE,
        None,
    ]
    assert len(_kept(files)) == 1


async def test_the_same_file_is_recognized(documents, files, slug) -> None:
    content = b"a;b\n1;2\n"

    assert await _upload(
        documents, slug, ("one.csv", content), ("two.csv", content)
    ) == [
        None,
        UploadProblem.ALREADY_HERE,
    ]
    assert len(_kept(files)) == 1


async def test_a_project_has_a_limit(documents, slug) -> None:
    sent = [(f"{n}.csv", f"a;{n}\n".encode()) for n in range(12)]

    assert (
        await _upload(documents, slug, *sent)
        == [None] * 10 + [UploadProblem.TOO_MANY] * 2
    )


async def test_the_name_of_a_file_is_never_a_path(documents, files, slug) -> None:
    name = "../../etc/passwd.csv"

    assert await _upload(documents, slug, (name, b"a;b\n")) == [None]

    (kept,) = _kept(files)
    assert "passwd" not in str(kept)
    assert kept.is_relative_to(files.folder)
    assert (await documents.all(READER, slug))[0].name == "passwd.csv"


async def test_an_upload_that_breaks_off_leaves_nothing(documents, files, slug) -> None:
    async def broken():
        async for chunk in chunks(("table.csv", b"a;b\n" * 1000)):
            yield chunk
            if chunk.offset:
                raise ConnectionError

    with pytest.raises(ConnectionError):
        [_ async for _ in documents.upload(EDITOR, slug, broken())]

    assert _kept(files) == []


@pytest.mark.parametrize("user", [READER, STRANGER])
async def test_only_editors_change_documents(documents, slug, tmp_path, user) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))

    with pytest.raises(ProjectNotFoundError):
        await _upload(documents, slug, ("a.csv", b"a;b\n"), user=user)
    with pytest.raises(ProjectNotFoundError):
        await documents.set_subject(user, slug, id_, "Pump")
    with pytest.raises(ProjectNotFoundError):
        await documents.delete(user, slug, id_)
    with pytest.raises(ProjectNotFoundError):
        await documents.read_again(user, slug, id_)

    assert [each.id for each in await documents.all(READER, slug)] == [id_]


async def test_a_stranger_sees_nothing(documents, slug, tmp_path) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))

    for call in (
        documents.all(STRANGER, slug),
        documents.file(STRANGER, slug, id_),
        documents.records(STRANGER, slug, id_, 1),
        documents.read_next(STRANGER, slug),
    ):
        with pytest.raises(ProjectNotFoundError):
            await call


async def test_a_document_belongs_to_one_project(
    documents, projects, new_project, slug, tmp_path
) -> None:
    """The person is an owner of both projects, but the address names the other one."""
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))
    other = await projects.create(OWNER, new_project("Fans"))

    for call in (
        documents.file(OWNER, other, id_),
        documents.records(OWNER, other, id_, 1),
        documents.set_subject(OWNER, other, id_, "Pump"),
        documents.delete(OWNER, other, id_),
        documents.read_again(OWNER, other, id_),
    ):
        with pytest.raises(DocumentNotFoundError):
            await call


async def test_a_document_is_read(documents, slug, tmp_path) -> None:
    path = pdf(tmp_path / "pump_manual.pdf", PUMP, "", PUMPE)
    id_ = await _add(documents, slug, path)

    assert await documents.read_next(READER, slug)
    assert not await documents.read_next(READER, slug)

    (read,) = await documents.all(READER, slug)
    assert (read.status, read.pages) == (DocumentStatus.READ, 3)
    assert read.page_kinds == ["p", "", "p"]
    assert read.languages == ["de", "en"]
    assert (read.subject, read.is_subject_confirmed) == ("pump manual", False)
    assert (read.empty_pages, read.needs_check) == (1, True)

    (record,) = await documents.records(READER, slug, id_, 3)
    assert record.kind == "prose"
    assert "Pumpe" in record.text
    assert await documents.records(READER, slug, id_, 2) == []


async def test_a_word_file_has_one_page_with_everything(
    documents, slug, tmp_path
) -> None:
    id_ = await _add(documents, slug, one_of_each(tmp_path)["word"])
    await documents.read_next(READER, slug)

    (read,) = await documents.all(READER, slug)
    assert (read.pages, sorted(read.page_kinds[0])) == (1, ["p", "t"])
    assert read.subject == "Pump unit", "its first heading"
    assert len(await documents.records(READER, slug, id_, 1)) == 2


async def test_a_picture_needs_a_check(documents, slug, tmp_path) -> None:
    await _add(documents, slug, one_of_each(tmp_path)["image"])
    await documents.read_next(READER, slug)

    assert (await documents.all(READER, slug))[0].needs_check


async def test_a_damaged_document_says_why(documents, slug) -> None:
    await _upload(documents, slug, ("manual.pdf", b"%PDF-1.7 and nothing else"))
    await documents.read_next(READER, slug)

    (failed,) = await documents.all(READER, slug)
    assert failed.status == DocumentStatus.FAILED
    assert failed.problem == ReadingProblem.DAMAGED
    assert failed.needs_check


async def test_an_interrupted_document_is_read_again(documents, slug, clock) -> None:
    """The server can stop while it reads."""

    async def stop(_: Path) -> Found:
        raise asyncio.CancelledError

    await _upload(documents, slug, ("a.csv", b"a;b\n1;2\n"))
    reads, documents._read = documents._read, stop
    with pytest.raises(asyncio.CancelledError):
        await documents.read_next(READER, slug)
    documents._read = reads

    assert not await documents.read_next(READER, slug), "somebody is reading it"
    clock.forward(3600)
    assert await documents.read_next(READER, slug)
    assert (await documents.all(READER, slug))[0].status == DocumentStatus.READ


def _finds(*kinds: str) -> Callable[[Path], Awaitable[Found]]:
    """Return a better reading program, which finds one record for each kind."""

    async def read(_: Path) -> Found:
        rest = {"section": "New", "page": 1, "bbox": None}
        records = [{"kind": kind, "text": f"new {kind}", **rest} for kind in kinds]
        return Found(pages=1, records=records)

    return read


async def test_a_document_is_read_again(documents, slug, tmp_path) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))
    await documents.read_next(READER, slug)
    await documents.set_subject(EDITOR, slug, id_, "Pump P-101")
    documents._read = _finds("prose", "table")

    await documents.read_again(EDITOR, slug, id_)

    (waiting,) = await documents.all(READER, slug)
    assert waiting.status == DocumentStatus.WAITING
    assert waiting.page_kinds == ["p"], "the old result stays until there is a new one"
    assert await documents.read_next(READER, slug)
    (read,) = await documents.all(READER, slug)
    assert (read.status, read.page_kinds) == (DocumentStatus.READ, ["pt"])
    assert (read.subject, read.is_subject_confirmed) == ("Pump P-101", True)
    found = await documents.records(READER, slug, id_, 1)
    assert [each.text for each in found] == ["new prose", "new table"]


async def test_a_failed_document_is_read_again(documents, slug) -> None:
    await _upload(documents, slug, ("manual.pdf", b"%PDF-1.7 and nothing else"))
    await documents.read_next(READER, slug)
    (failed,) = await documents.all(READER, slug)
    documents._read = _finds("prose")

    await documents.read_again(EDITOR, slug, failed.id)
    await documents.read_next(READER, slug)

    (read,) = await documents.all(READER, slug)
    assert (read.status, read.problem) == (DocumentStatus.READ, "")


async def test_the_old_result_stays_if_reading_again_fails(
    documents, slug, tmp_path
) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))
    await documents.read_next(READER, slug)

    async def fail(_: Path) -> Found:
        raise ReadingFailedError(ReadingProblem.TOO_SLOW)

    documents._read = fail
    await documents.read_again(EDITOR, slug, id_)
    await documents.read_next(READER, slug)

    assert (await documents.all(READER, slug))[0].problem == ReadingProblem.TOO_SLOW
    assert len(await documents.records(READER, slug, id_, 1)) == 1


async def test_a_document_that_is_being_read_does_not_wait_again(
    documents, slug, tmp_path
) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))
    read = documents._read

    async def ask_meanwhile(path: Path) -> Found:
        await documents.read_again(EDITOR, slug, id_)
        return await read(path)

    documents._read = ask_meanwhile

    assert await documents.read_next(READER, slug)
    assert not await documents.read_next(READER, slug)


async def test_a_document_can_be_deleted_while_it_is_read(
    documents, slug, tmp_path
) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))

    async def slow(_: Path) -> Found:
        await documents.delete(EDITOR, slug, id_)
        raise ReadingFailedError(ReadingProblem.DAMAGED)

    documents._read = slow

    assert await documents.read_next(READER, slug)
    assert await documents.all(READER, slug) == []


async def test_a_subject_is_corrected_and_confirmed(documents, slug, tmp_path) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))

    await documents.set_subject(EDITOR, slug, id_, "  Pump P-101 ")
    await documents.read_next(READER, slug)

    (document,) = await documents.all(READER, slug)
    assert (document.subject, document.is_subject_confirmed) == ("Pump P-101", True)


async def test_a_deleted_document_leaves_nothing(
    documents, files, slug, tmp_path
) -> None:
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))
    await documents.read_next(READER, slug)

    assert await documents.delete(EDITOR, slug, id_) == 1, "the number of its records"

    assert await documents.all(READER, slug) == []
    assert _kept(files) == []


async def test_others_hear_of_a_deleted_document(
    documents, slug, tmp_path, database
) -> None:
    """What they keep about it is deleted in the same step, or nothing is."""
    id_ = await _add(documents, slug, pdf(tmp_path / "manual.pdf"))

    async def fail(_: object, document_id: int) -> None:
        assert document_id == id_
        raise RuntimeError

    documents._before_delete = fail
    with pytest.raises(RuntimeError):
        await documents.delete(EDITOR, slug, id_)

    (document,) = await documents.all(READER, slug)
    assert (await documents.file(READER, slug, document.id)).path.exists()


async def test_the_file_comes_back_as_it_was(documents, slug, tmp_path) -> None:
    path = pdf(tmp_path / "manual.pdf")
    id_ = await _add(documents, slug, path)

    file = await documents.file(READER, slug, id_)

    assert file.path.read_bytes() == path.read_bytes()
    assert (file.name, file.media_type) == ("manual.pdf", "application/pdf")


async def test_the_files_go_with_their_project(
    documents, files, slug, tmp_path
) -> None:
    await _add(documents, slug, pdf(tmp_path / "manual.pdf"))
    (kept,) = _kept(files)

    files.delete_project(int(kept.parent.name))
    files.delete_project(int(kept.parent.name))

    assert _kept(files) == []


async def test_a_project_knows_how_much_it_has(
    documents, projects, slug, *, database, users, new_project, tmp_path
) -> None:
    other = await projects.create(OWNER, new_project("Fans"))
    await _add(documents, slug, pdf(tmp_path / "one.pdf", PUMP, PUMP))
    await _add(documents, slug, pdf(tmp_path / "two.pdf", PUMPE))
    while await documents.read_next(EDITOR, slug):
        pass
    counting = ProjectService(
        session=database,
        users=lambda: users,
        count_documents=document_repo.count_by_project,
    )

    found = {p.slug: (p.documents, p.pages) for p in await counting.mine(OWNER)}
    assert found == {slug: (2, 3), other: (0, 0)}
    opened = await counting.open(READER, slug)
    assert (opened.documents, opened.pages) == (2, 3)
