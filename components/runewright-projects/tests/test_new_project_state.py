"""The questions and the dialog for a new project."""

import pytest
import reflex as rx
from runewright_projects.state.new_project_state import NewProjectState
from runewright_projects.state.projects_state import ProjectsState
from runewright_ui.texts import text

from tests.support.projects import OWNER, run

QUESTIONS = [f"Which parts does chiller {number} have?" for number in range(1, 6)]
FORM = {"name": "Chiller", "questions": "\n".join(QUESTIONS), "en": "on"}


@pytest.fixture
async def state(signed_in, slug) -> NewProjectState:
    root = rx.State(_reflex_internal_init=True)
    await run(await root.get_state(ProjectsState), "load_projects")
    return await root.get_state(NewProjectState)


async def test_five_questions_are_enough_to_begin(state) -> None:
    assert (state.progress, state.is_ready) == ("No question yet", False)

    for question in QUESTIONS[:4]:
        await run(state, "add_question", {"question": f"  {question} "})
    assert (state.progress, state.is_ready) == ("4 of 5 questions", False)

    await run(state, "add_question", {"question": QUESTIONS[4]})
    assert (state.progress, state.is_ready) == ("5 questions, ready to begin", True)
    assert state.questions == QUESTIONS
    assert state.last_questions == [
        {"number": "4", "text": QUESTIONS[3]},
        {"number": "5", "text": QUESTIONS[4]},
    ]


@pytest.mark.parametrize("nothing", [{"question": "  "}, {"question": ""}, {}])
async def test_an_empty_question_is_not_added(state, nothing) -> None:
    await run(state, "add_question", nothing)

    assert state.questions == []


async def test_a_long_question_is_cut(state) -> None:
    """The field stops at 500 characters, but the browser is not the only sender."""
    await run(state, "add_question", {"question": "x" * 600})

    assert state.questions == ["x" * 500]


async def test_a_second_click_creates_no_second_project(state, projects) -> None:
    await run(state, "open_dialog")
    await run(state, "create", FORM)
    await run(state, "create", FORM)

    assert len(await projects.mine(OWNER)) == 2


async def test_a_line_with_only_spaces_is_no_question(state) -> None:
    await run(state, "open_dialog")
    await run(state, "create", FORM | {"questions": f"{FORM['questions']}\n  \n"})

    assert state.questions_error == ""
    assert state.questions == QUESTIONS


async def test_a_new_project_gets_a_card(state, projects) -> None:
    for question in QUESTIONS:
        await run(state, "add_question", {"question": question})
    await run(state, "open_dialog")
    await run(state, "create", FORM)

    assert not state.is_dialog_open
    assert "Chiller" in [card.name for card in state.cards]
    assert state.progress == "Project created. Add your documents next."
    assert not state.is_ready
    created = await projects.open(OWNER, "chiller")
    assert (created.languages, created.profile) == (["en"], "local")
    assert created.questions == QUESTIONS

    await run(state, "add_question", {"question": "Which room is it in?"})
    assert state.questions == ["Which room is it in?"]
    assert state.progress == "1 of 5 questions"


async def test_a_new_project_says_what_is_missing(state, projects) -> None:
    await run(state, "open_dialog")
    await run(state, "create", {"name": " ", "questions": "Only one?\n\n"})

    assert state.is_dialog_open
    assert state.name_error == text("projects.problem.name")
    assert state.questions_error == text("projects.problem.questions")
    assert state.languages_error == text("projects.problem.languages")
    assert state.customer_agreed_error == ""
    assert len(await projects.mine(OWNER)) == 1


async def test_a_cloud_project_needs_the_confirmation(state, projects) -> None:
    await run(state, "open_dialog")
    await run(state, "choose_profile", "cloud")
    await run(state, "create", FORM)

    assert state.customer_agreed_error == text("projects.problem.customer_agreed")
    assert len(await projects.mine(OWNER)) == 1

    await run(state, "create", FORM | {"customer_agreed": "on"})
    assert (await projects.open(OWNER, "chiller")).profile == "cloud"


async def test_nothing_is_created_without_a_session(state, signed_in, projects) -> None:
    await run(state, "open_dialog")
    signed_in.user_id = 0

    assert "/login" in str(await run(state, "create", FORM))
    assert len(await projects.mine(OWNER)) == 1


async def test_a_failure_keeps_the_dialog_open(state, projects, monkeypatch) -> None:
    async def broken(*_: object) -> None:
        raise OSError("no connection")

    monkeypatch.setattr(projects, "create", broken)
    await run(state, "open_dialog")

    sent = await run(state, "create", FORM)

    assert text("error.save") in str(sent)
    assert state.is_dialog_open
    assert not state.is_saving


async def test_the_dialog_forgets_its_errors(state) -> None:
    await run(state, "open_dialog")
    await run(state, "create", {})
    await run(state, "close_dialog")
    await run(state, "open_dialog")

    assert state.name_error == state.questions_error == state.languages_error == ""
