"""The frame of all pages, see section 3 of the UI spec."""

import re

import pytest
import reflex as rx
from runewright_ui.texts import text

from runewright_app.components.frame import app_frame, project_frame, unbuilt_view
from runewright_app.navigation import Tab

PLAIN = str(app_frame("the content"))
PROJECT = str(project_frame(Tab.ONTOLOGY)(rx.text("the content")))
SHARE = str(project_frame(Tab.SHARE)(rx.text("the content")))
TABS = [tab for tab in Tab if tab is not Tab.SHARE]


@pytest.mark.parametrize("frame", [PLAIN, PROJECT])
def test_every_frame_has_the_way_home_and_the_account(frame: str) -> None:
    assert "the content" in frame
    assert text("frame.home") in frame
    for part in ('"/projects"', '"/profile"', "toggleColorMode"):
        assert part in frame
    assert '"/admin/users"' in frame
    assert '"/admin/models"' in frame
    assert "login_state.logout" in frame


def test_the_account_menu_switches_the_language() -> None:
    menu = PLAIN[PLAIN.index("toggleColorMode") - 2000 :]

    assert "rw-language" in menu
    assert '"Deutsch"' in menu
    assert '"English"' in menu


def test_a_frame_can_have_a_button_of_its_page() -> None:
    assert "the button" in str(app_frame("the content", right="the button"))


@pytest.mark.parametrize("tab", TABS)
def test_a_project_has_five_tabs(tab: Tab) -> None:
    assert f'?.["slug"]+"/{tab}"' in PROJECT.replace(" ", "")
    assert text(f"tab.{tab}") in PROJECT
    assert f'"/{tab}"' not in PLAIN


def test_the_documents_come_first() -> None:
    """The work in a project begins with them."""
    names = [text(f"tab.{tab}") for tab in TABS]

    assert names[:2] == ["Documents", "Workbench"]
    bar = PROJECT[PROJECT.index(text("frame.pages")) :]
    places = [bar.index(f'"/{tab}"') for tab in TABS]
    assert places == sorted(places)


def test_only_the_open_tab_is_marked() -> None:
    assert PROJECT.count('"aria-current":"page"') == 1
    assert SHARE.count('"aria-current":"page"') == 1
    share = SHARE[SHARE.index('"aria-current":"page"') :]
    assert text("tab.share") in share[:600], "the button Share is marked"


def test_only_an_owner_shares() -> None:
    role = r'role"\][^"]{0,40}'

    assert re.search(role + r'"owner".{0,900}"Share"', PROJECT)


def test_an_open_page_says_again_and_again_that_the_person_is_here() -> None:
    assert "seconds:20" in PROJECT
    assert PROJECT.count("runs_state.refresh") == 1
    assert PROJECT.count("frame_state.refresh") == 1
    assert "frame_state.refresh" not in PLAIN

    libraries = project_frame(Tab.ONTOLOGY)(rx.fragment())._get_all_imports()
    assert any(library.endswith("timer.js") for library in libraries)


def test_the_dock_is_only_in_a_project() -> None:
    for key in ("dock.idle", "dock.start", "dock.open", "run.new"):
        assert text(key) in PROJECT
        assert text(key) not in PLAIN


def test_the_page_runs_only_needs_the_dock_for_another_run() -> None:
    """The page has all buttons itself, see the board of this page."""
    runs = str(project_frame(Tab.RUNS)(rx.text("the content")))

    assert "shows_other_run" in runs
    assert "shows_other_run" not in PROJECT


def test_a_project_says_when_it_is_missing_or_the_window_is_small() -> None:
    for key in ("frame.missing", "frame.missing_hint", "frame.small"):
        assert text(key) in PROJECT


def test_a_page_that_does_not_exist_yet_says_so() -> None:
    view = str(unbuilt_view(Tab.ONTOLOGY))

    assert text("frame.unbuilt") in view
    assert '"Ontology"' in view
    assert " will be here in a later version." in view
