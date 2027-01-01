"""Uploading files, and correcting and deleting documents."""

import pytest
import reflex as rx
from reflex.istate.data import ReflexURL, RouterData
from runewright_documents import DocumentService
from runewright_documents.state.edit_state import EditState
from runewright_documents.state.preview_state import PreviewState
from runewright_documents.state.upload_state import UploadState
from runewright_projects import ProjectNotFoundError
from runewright_ui.texts import text

from tests.support.documents import chunks, one_of_each
from tests.support.projects import EDITOR, READER, run


@pytest.fixture
async def root(signed_in, documents: DocumentService, slug) -> rx.State:
    signed_in.user_id = EDITOR
    root = rx.State(_reflex_internal_init=True)
    url = f"http://localhost:8080/p/{slug}/documents"
    root.router = RouterData(url=ReflexURL(url))
    await run(await root.get_state(PreviewState), "load_page")
    return root


@pytest.fixture
async def upload(root) -> UploadState:
    return await root.get_state(UploadState)


@pytest.fixture
async def edit(root, upload) -> EditState:
    """A project with one table that was read."""
    await run(upload, "receive", chunks(("parts.csv", b"Part;Mass\nShaft;2\n")))
    preview = await root.get_state(PreviewState)
    await run(preview, "read_waiting")
    return await root.get_state(EditState)


async def test_uploaded_files_appear_and_are_read(upload, tmp_path) -> None:
    paths = one_of_each(tmp_path)
    sent = [(path.name, path.read_bytes()) for path in paths.values()]

    events = await run(upload, "receive", chunks(*sent))

    assert upload.count == len(paths)
    assert upload.is_reading
    assert "load_page" in str(events), "the first document of a project opens"
    assert not upload.is_uploading


async def test_later_uploads_keep_the_open_document(upload) -> None:
    await run(upload, "receive", chunks(("a.csv", b"a;b\n")))

    events = str(await run(upload, "receive", chunks(("b.csv", b"b;c\n"))))

    assert "read_waiting" in events
    assert "load_page" not in events


async def test_a_refused_file_says_why(upload) -> None:
    sent = [("manual.pdf", b"MZ\x00"), ("a.csv", b"a;b\n"), ("b.csv", b"a;b\n")]

    events = str(await run(upload, "receive", chunks(*sent)))

    assert "manual.pdf" in events
    assert text("documents.problem.unknown_type") in events
    assert "b.csv" in events
    assert text("documents.problem.already_here") in events
    assert upload.count == 1


async def test_the_upload_shows_how_far_it_is(upload) -> None:
    await run(upload, "show_progress", {"progress": 0.456})

    assert (upload.is_uploading, upload.percent) == (True, 46)

    # This can arrive after the server has taken the last file.
    await run(upload, "show_progress", {"progress": 1})
    assert not upload.is_uploading


async def test_the_browser_refuses_files_without_sending_them(upload) -> None:
    events = str(
        await run(
            upload,
            "refuse",
            [
                {
                    "file": {"path": "./setup.exe"},
                    "errors": [{"code": "file-invalid-type"}, {"code": "other"}],
                },
                {
                    "file": {"path": "film.pdf"},
                    "errors": [{"code": "file-too-large"}],
                },
            ],
        )
    )

    assert '"setup.exe"' in events
    assert text("documents.problem.unknown_type") in events
    assert "film.pdf" in events
    assert text("documents.problem.too_large") in events


async def test_the_browser_knows_how_large_a_file_can_be(upload) -> None:
    assert upload.max_bytes == 50_000


async def test_a_reader_cannot_upload(upload, signed_in, documents, slug) -> None:
    signed_in.user_id = READER

    events = await run(upload, "receive", chunks(("a.csv", b"a;b\n")))

    assert text("error.save") in str(events)
    assert await documents.all(READER, slug) == []


async def test_nobody_uploads_without_a_session(
    upload, signed_in, documents, slug
) -> None:
    signed_in.user_id = 0

    events = await run(upload, "receive", chunks(("a.csv", b"a;b\n")))

    assert "/login" in str(events)
    assert await documents.all(READER, slug) == []


async def test_a_subject_is_corrected(edit) -> None:
    id_ = edit.rows[0].id
    await run(edit, "ask_for_subject", id_)
    assert (edit.dialog, edit.name, edit.subject) == ("subject", "parts.csv", "parts")

    await run(edit, "save_subject", {"subject": "Parts of the pump"})

    assert edit.dialog == ""
    assert edit.rows[0].state == text("documents.state.confirmed")
    await run(edit, "ask_for_subject", id_)
    assert edit.subject == "Parts of the pump"


async def test_a_subject_is_not_empty(edit) -> None:
    await run(edit, "ask_for_subject", edit.rows[0].id)

    await run(edit, "save_subject", {"subject": "  "})

    assert edit.dialog == "subject"
    assert edit.subject_error == text("documents.subject_missing")
    await run(edit, "close")
    await run(edit, "ask_for_subject", edit.rows[0].id)
    assert edit.subject_error == ""


async def test_a_document_is_deleted_after_a_question(edit, slug) -> None:
    await run(edit, "ask_to_delete", edit.rows[0].id)
    assert edit.warning == text("documents.delete_hint.one")

    events = str(await run(edit, "delete"))

    assert edit.dialog == ""
    assert "parts.csv is deleted" in events
    assert f"/p/{slug}/documents" in events


async def test_a_document_is_read_again_at_once(edit) -> None:
    sent = str(await run(edit, "read_again", edit.rows[0].id))

    assert "read_waiting" in sent
    assert edit.rows[0].state == text("documents.state.waiting")


async def test_only_an_editor_reads_a_document_again(
    edit, signed_in, documents, slug
) -> None:
    id_ = edit.rows[0].id
    signed_in.user_id = READER
    assert text("documents.not_found") in str(await run(edit, "read_again", id_))

    signed_in.user_id = 0
    assert "/login" in str(await run(edit, "read_again", id_))

    assert not (await documents.all(READER, slug))[0].is_open


async def test_a_document_that_is_gone_says_so(edit, documents, slug) -> None:
    id_ = edit.rows[0].id
    await run(edit, "ask_to_delete", id_)
    await documents.delete(EDITOR, slug, id_)

    assert text("documents.not_found") in str(await run(edit, "delete"))


async def test_a_reader_cannot_change_a_document(
    edit, signed_in, documents, slug
) -> None:
    await run(edit, "ask_to_delete", edit.rows[0].id)
    signed_in.user_id = READER

    refused = text("documents.not_found")
    assert refused in str(await run(edit, "save_subject", {"subject": "Pump"}))
    assert refused in str(await run(edit, "delete"))

    (document,) = await documents.all(READER, slug)
    assert not document.is_subject_confirmed


@pytest.mark.parametrize("event", ["save_subject", "delete"])
async def test_a_failure_says_that_nothing_changed(
    edit, documents, monkeypatch, event
) -> None:
    async def broken(*_: object) -> None:
        raise OSError("no connection")

    for name in ("delete", "set_subject"):
        monkeypatch.setattr(documents, name, broken)
    await run(edit, "ask_to_delete", edit.rows[0].id)

    args = ({"subject": "Pump"},) if event == "save_subject" else ()
    assert text("error.save") in str(await run(edit, event, *args))


async def test_nothing_changes_without_a_session(
    edit, signed_in, documents, slug
) -> None:
    await run(edit, "ask_to_delete", edit.rows[0].id)
    signed_in.user_id = 0

    assert "/login" in str(await run(edit, "delete"))
    assert "/login" in str(await run(edit, "save_subject", {"subject": "Pump"}))

    with pytest.raises(ProjectNotFoundError):
        await documents.delete(READER, slug, edit.edited)
