"""The frame of a project: where a person is, and who else is here."""

import pytest
import reflex as rx
from reflex.istate.data import ReflexURL, RouterData

from tests.support.projects import EDITOR, OWNER, READER, STRANGER, run

from runewright_app.navigation import Place, Tab, place_of
from runewright_app.states.frame_state import FrameState


@pytest.mark.parametrize(
    ("path", "place"),
    [
        ("/p/pump-station/workbench", Place("pump-station", Tab.WORKBENCH)),
        ("/p/pump-station/runs/", Place("pump-station", Tab.RUNS)),
        ("/p/pump-station/share", Place("pump-station", Tab.SHARE)),
        ("/p/pump-station/no-such-page", None),
        ("/p/pump-station", None),
        ("/projects", None),
        ("", None),
    ],
)
def test_the_address_says_where_a_person_is(path: str, place: Place | None) -> None:
    assert place_of(path) == place


@pytest.fixture
async def state(signed_in, slug) -> FrameState:
    root = rx.State(_reflex_internal_init=True)
    return await root.get_state(FrameState)


async def _go(state: FrameState, path: str) -> None:
    root = state.parent_state
    assert root is not None
    root.router = RouterData(url=ReflexURL(f"http://localhost:8080{path}"))
    await run(state, "refresh")


async def test_the_frame_shows_the_open_project(state) -> None:
    await _go(state, "/p/pump-station/documents")

    assert state.project is not None
    assert (state.project.name, state.project.role) == ("Pump station", "owner")
    assert state.visitors == [], "the person knows that they are here"
    assert not state.is_missing


@pytest.mark.parametrize("slug_", ["pump-station", "no-such-project"])
async def test_a_foreign_project_looks_like_none(state, signed_in, slug_) -> None:
    signed_in.user_id = STRANGER

    await _go(state, f"/p/{slug_}/workbench")

    assert state.is_missing
    assert (state.project, state.projects, state.visitors) == (None, [], [])


async def test_a_change_of_the_project_hides_the_old_one(
    state, signed_in, projects, new_project
) -> None:
    await _go(state, "/p/pump-station/workbench")

    await _go(state, "/p/foreign/workbench")

    assert (state.project, state.visitors, state.is_missing) == (None, [], True)


async def test_two_people_see_each_other(state, signed_in, clock) -> None:
    await _go(state, "/p/pump-station/workbench")
    signed_in.user_id = EDITOR
    await _go(state, "/p/pump-station/runs")

    assert [(v.name, v.page) for v in state.visitors] == [("Jo F.", "workbench")]

    clock.forward(61)
    await run(state, "refresh")
    assert state.visitors == []


async def test_a_removed_member_loses_the_open_page(
    state, signed_in, projects, slug
) -> None:
    signed_in.user_id = READER
    await _go(state, "/p/pump-station/workbench")
    await projects.remove_member(OWNER, slug, READER)

    await run(state, "refresh")

    assert (state.project, state.visitors, state.is_missing) == (None, [], True)


async def test_nothing_is_shown_without_a_session(state, signed_in) -> None:
    signed_in.user_id = 0

    await _go(state, "/p/pump-station/workbench")

    assert (state.project, state.visitors) == (None, [])


async def test_the_switch_finds_a_project_by_its_name(
    state, projects, new_project
) -> None:
    for number in range(6):
        await projects.create(OWNER, new_project(f"Chiller {number}"))
    await _go(state, "/p/pump-station/workbench")

    # The open project comes first, because it was opened last
    assert [p.name for p in state.offered] == [
        "Pump station",
        *(f"Chiller {number}" for number in (5, 4, 3, 2)),
    ]

    await run(state, "search", "LLER 0")
    assert [p.name for p in state.offered] == ["Chiller 0"]


async def test_closing_the_switch_ends_the_search(state) -> None:
    """Mantine then sends an event without a text."""
    await _go(state, "/p/pump-station/workbench")

    await run(state, "search", "xyz")
    assert state.offered == []

    await run(state, "search", None)
    assert [p.name for p in state.offered] == ["Pump station"]
