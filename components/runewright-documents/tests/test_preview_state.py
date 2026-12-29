"""The list of the documents and the preview beside it."""

import pytest
import reflex as rx
from reflex.istate.data import ReflexURL, RouterData
from runewright_documents import DocumentService
from runewright_documents.backend.models import DocumentStatus
from runewright_documents.state.preview_state import PreviewState
from runewright_ui.texts import text

from tests.support.documents import PUMP, PUMPE, chunks, one_of_each, pdf
from tests.support.projects import EDITOR, READER, STRANGER, run


@pytest.fixture
async def state(signed_in, documents: DocumentService, slug, tmp_path) -> PreviewState:
    """A project with a manual of eight pages, and a picture that needs a check."""
    pages = [f"{PUMP if n % 2 else PUMPE} Page {n}." for n in range(1, 9)]
    picture = one_of_each(tmp_path)["image"]
    paths = [pdf(tmp_path / "manual.pdf", *pages), picture]
    sent = [(path.name, path.read_bytes()) for path in paths]
    assert [o.problem async for o in documents.upload(EDITOR, slug, chunks(*sent))] == [
        None,
        None,
    ]
    while await documents.read_next(EDITOR, slug):
        pass
    signed_in.user_id = EDITOR
    root = rx.State(_reflex_internal_init=True)
    state = await root.get_state(PreviewState)
    _visit(state, slug)
    await run(state, "load_page")
    return state


def _visit(state: rx.State, slug: str, query: str = "") -> None:
    root = state
    while root.parent_state:
        root = root.parent_state
    url = f"http://localhost:8080/p/{slug}/documents{query}"
    root.router = RouterData(url=ReflexURL(url))


async def test_the_page_opens_the_first_document(state) -> None:
    assert [row.name for row in state.rows] == ["manual.pdf", "photo.png"]
    assert (state.name, state.page, state.pages) == ("manual.pdf", 1, 8)
    assert "Page 1." in state.records[0].text
    assert state.can_edit
    assert not state.is_loading


async def test_the_address_names_the_document_and_the_page(state, slug) -> None:
    id_ = state.rows[0].id
    _visit(state, slug, f"?doc={id_}&page=6")
    await run(state, "load_page")

    assert (state.name, state.page) == ("manual.pdf", 6)
    assert "Page 6." in state.records[0].text


@pytest.mark.parametrize("query", ["?doc=99", "?doc=x&page=y", "?doc=-1", "?page=2"])
async def test_a_wrong_address_opens_the_first_document(state, slug, query) -> None:
    _visit(state, slug, query)
    await run(state, "load_page")

    assert (state.name, state.page) == ("manual.pdf", 1)


async def test_a_page_outside_of_the_document_is_the_last_one(state, slug) -> None:
    _visit(state, slug, f"?doc={state.rows[0].id}&page=500")
    await run(state, "load_page")

    assert state.page == 8


async def test_another_document_gets_its_own_address(state, slug) -> None:
    picture = state.rows[1].id

    sent = await run(state, "open_document", picture, 1)

    assert f"/p/{slug}/documents?doc={picture}&page=1" in str(sent)
    assert (state.name, state.records) == ("photo.png", [])


async def test_another_document_is_loading_until_its_records_are_there(state) -> None:
    """Without this, the view "As read" says that nothing was read."""
    assert not state.is_opening

    await run(state, "open_document", state.rows[1].id, 1)
    assert state.is_opening

    await run(state, "load_page")
    assert not state.is_opening


async def test_a_page_is_turned_without_loading_everything(state) -> None:
    sent = await run(state, "go_to", 3)

    assert state.page == 3
    assert "Page 3." in state.records[0].text
    assert f"?doc={state.rows[0].id}&page=3" in str(sent)
    assert "replaceState" in str(sent)


async def test_scrolling_opens_a_page_but_does_not_turn_to_it(state) -> None:
    """The preview goes to a page only if ``turns`` changes, so a late answer does not
    pull the reader back."""
    before = state.turns

    sent = await run(state, "scrolled_to", state.document_id, 6)

    assert (state.page, state.turns) == (6, before)
    assert "Page 6." in state.records[0].text
    assert "page=6" in str(sent)


async def test_a_page_of_a_document_that_is_no_longer_open_is_ignored(state) -> None:
    await run(state, "scrolled_to", state.rows[1].id, 6)

    assert (state.name, state.page) == ("manual.pdf", 1)


@pytest.mark.parametrize("asked", [2, 99])
async def test_the_reader_can_scroll_before_the_document_is_read(
    state, documents, tmp_path, asked: int
) -> None:
    """Until then nobody knows how many pages it has."""
    file = pdf(tmp_path / "new.pdf", PUMP, PUMPE).read_bytes()
    async for _ in documents.upload(EDITOR, state.slug, chunks(("new.pdf", file))):
        pass
    await run(state, "load_page")
    await run(state, "open_document", state.rows[-1].id, 1)
    assert state.is_unread

    await run(state, "scrolled_to", state.document_id, asked)
    await run(state, "read_waiting")

    assert (state.pages, state.page) == (2, 2)
    assert PUMPE in state.records[0].text


async def test_only_a_person_turns_the_page(state) -> None:
    before = state.turns
    await run(state, "refresh")
    assert state.turns == before

    await run(state, "go_to", 3)
    await run(state, "open_document", state.document_id, 5)
    await run(state, "load_page")
    assert state.turns == before + 3


async def test_there_is_no_page_before_the_first(state) -> None:
    await run(state, "go_to", 0)
    assert state.page == 1

    await run(state, "go_to", 9)
    assert state.page == 8


async def test_the_page_map_of_the_open_document_turns_the_page(state) -> None:
    sent = await run(state, "open_document", state.rows[0].id, 5)

    assert not state.is_opening
    assert "replaceState" in str(sent)
    assert "Page 5." in state.records[0].text


async def test_every_page_stands_beside_the_open_one(state) -> None:
    await run(state, "go_to", 4)

    assert state.page_kinds == ["p"] * 8


async def test_the_view_changes_to_what_was_read(state) -> None:
    await run(state, "show_view", "read")
    assert state.is_as_read

    await run(state, "show_view", "page")
    assert not state.is_as_read


async def test_the_zoom_has_limits(state) -> None:
    for _ in range(10):
        await run(state, "zoom_in")
    assert state.zoom == 200

    for _ in range(10):
        await run(state, "zoom_out")
    assert state.zoom == 50


async def test_the_filter_shows_what_needs_a_check_and_opens_it(state) -> None:
    sent = await run(state, "show_only_to_check", True)

    assert [row.name for row in state.rows] == ["photo.png"]
    assert (state.count, state.count_to_check) == (2, 1)
    assert f"doc={state.rows[0].id}" in str(sent)

    await run(state, "show_only_to_check", False)
    assert len(state.rows) == 2


async def test_a_long_list_comes_in_parts(state) -> None:
    first = state._documents[0]
    many = [first.model_copy(update={"id": n}) for n in range(1, 251)]
    state._documents = many

    assert len(state.rows) == 100
    assert state.has_more
    await run(state.parent_state, "show_more")
    await run(state.parent_state, "show_more")
    assert len(state.rows) == 250
    assert not state.has_more


async def test_an_open_page_notices_what_others_do(state, documents, slug) -> None:
    id_ = state.rows[0].id
    await run(state, "go_to", 3)
    await documents.set_subject(EDITOR, slug, id_, "Pump")

    await run(state, "refresh")

    assert state.rows[0].state == text("documents.state.confirmed")
    assert state.page == 3


async def test_a_deleted_document_closes(state, documents, slug) -> None:
    await documents.delete(EDITOR, slug, state.rows[0].id)

    await run(state, "refresh")

    assert state.name == "photo.png"


async def test_a_reader_only_looks(state, signed_in) -> None:
    signed_in.user_id = READER
    await run(state, "load_page")

    assert len(state.rows) == 2
    assert not state.can_edit


@pytest.mark.parametrize("event", ["load_page", "refresh"])
async def test_a_stranger_gets_no_data(state, signed_in, event) -> None:
    signed_in.user_id = STRANGER

    await run(state, event)

    assert (state.rows, state.records, state.name) == ([], [], "")


async def test_nothing_is_loaded_without_a_session(state, signed_in) -> None:
    signed_in.user_id = 0

    for event, args in {
        "load_page": (),
        "refresh": (),
        "go_to": (2,),
        "open_document": (1, 1),
        "show_only_to_check": (True,),
    }.items():
        assert "/login" in str(await run(state, event, *args)), event
    assert state.page == 1


async def test_a_failure_is_shown(state, documents, monkeypatch) -> None:
    async def broken(*_: object) -> None:
        raise OSError("no connection")

    monkeypatch.setattr(documents, "all", broken)

    assert text("error.load") in str(await run(state, "load_page"))
    assert not state.is_loading


async def test_a_waiting_document_is_read_when_the_page_opens(
    state, documents, slug
) -> None:
    async for _ in documents.upload(EDITOR, slug, chunks(("new.csv", b"a;b\n1;2\n"))):
        pass

    sent = await run(state, "load_page")
    assert "read_waiting" in str(sent)
    assert state.is_reading

    await run(state, "read_waiting")
    assert state.rows[2].found == "1 table"
    assert not state.is_reading
    statuses = {each.status for each in await documents.all(READER, slug)}
    assert statuses == {DocumentStatus.READ}
