"""The list of the projects."""

import pytest
import reflex as rx
from runewright_projects.state.projects_state import ProjectsState
from runewright_ui.texts import text

from tests.support.projects import STRANGER, run


@pytest.fixture
async def state(signed_in, slug) -> ProjectsState:
    root = rx.State(_reflex_internal_init=True)
    state = await root.get_state(ProjectsState)
    await run(state, "load_projects")
    return state


async def test_the_page_shows_the_projects_and_the_team(state) -> None:
    assert not state.is_loading
    assert [p.name for p in state.projects] == ["Pump station"]
    assert len(state.team) == 3
    assert [card.name for card in state.cards] == ["Pump station"]
    assert {each.name for each in state.activities} == {"You", "Lena K.", "Aiko R."}


async def test_a_stranger_gets_no_data(state, signed_in) -> None:
    signed_in.user_id = STRANGER

    await run(state, "load_projects")

    assert (state.projects, state.team, state.activities) == ([], [], [])


async def test_nothing_happens_without_a_session(state, signed_in) -> None:
    signed_in.user_id = 0
    before = list(state.projects)

    assert "/login" in str(await run(state, "load_projects"))
    assert state.projects == before


async def test_a_failure_is_shown_and_ends_the_loading(
    state, projects, monkeypatch
) -> None:
    async def broken(_: int) -> None:
        raise OSError("no connection")

    monkeypatch.setattr(projects, "mine", broken)
    state.is_loading = True

    sent = await run(state, "load_projects")

    assert text("error.load") in str(sent)
    assert not state.is_loading
    assert len(state.projects) == 1, "the page keeps what it has"
