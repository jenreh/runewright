"""The dialogs in which an owner manages a project."""

import pytest
import reflex as rx
from runewright_projects.state.members_state import MembersState
from runewright_projects.state.projects_state import ProjectsState
from runewright_ui.texts import text

from tests.support.projects import EDITOR, OWNER, READER, run


@pytest.fixture
async def state(signed_in, slug) -> MembersState:
    root = rx.State(_reflex_internal_init=True)
    await run(await root.get_state(ProjectsState), "load_projects")
    return await root.get_state(MembersState)


async def test_an_owner_invites_a_person(state) -> None:
    await run(state, "invite_people")
    await run(state, "invite", {"email": "4@x.test", "role": "editor"})

    assert [(m.name, m.role) for m in state.people][-1] == ("Tom", "editor")
    assert state.email_error == ""


async def test_only_an_invitation_empties_the_form(
    state, projects, new_project
) -> None:
    """A person can choose the project and type at once without losing letters."""
    other = await projects.create(OWNER, new_project("Zebra"))
    await run(state.parent_state, "load_projects")
    await run(state, "invite_people")
    before = state.form_version

    await run(state, "choose_project", other)
    await run(state, "invite", {"email": "nobody@x.test", "role": "reader"})
    assert state.form_version == before

    await run(state, "invite", {"email": "4@x.test", "role": "reader"})
    assert state.form_version == before + 1


async def test_an_invitation_says_why_it_failed(state) -> None:
    await run(state, "invite_people")
    await run(state, "invite", {"email": "nobody@x.test", "role": "reader"})

    assert state.email_error == text("projects.refused.unknown_person")


async def test_the_invitation_begins_with_an_own_project(
    state, signed_in, projects, new_project
) -> None:
    """The first card can be a project in which the person only reads."""
    signed_in.user_id = READER
    own = await projects.create(READER, new_project("Zebra"))
    await projects.arrive(READER, "pump-station", "workbench")
    await run(state.parent_state, "load_projects")
    assert [p.slug for p in state.projects] == ["pump-station", own]

    await run(state, "invite_people")
    assert (state.chosen, state.is_owner) == (own, True)

    await run(state, "choose_project", "pump-station")
    assert (state.chosen, state.is_owner) == ("pump-station", False)
    assert [m.name for m in state.people] == ["Jo F.", "Lena K.", "Aiko R."]


@pytest.mark.parametrize("person", [EDITOR, READER])
async def test_only_an_owner_manages_people(state, signed_in, person) -> None:
    signed_in.user_id = person
    await run(state, "invite_people")
    before = list(state.team)

    for name, args in {
        "invite": ({"email": "4@x.test", "role": "reader"},),
        "set_role": (READER, "owner"),
        "remove_member": (READER,),
        "delete": ({"name": "Pump station"},),
    }.items():
        shown = [*await run(state, name, *args), state.email_error, state.name_error]
        assert text("projects.not_found") in str(shown), name

    await run(state.parent_state, "load_projects")
    assert state.team == before


async def test_an_owner_changes_a_role(state) -> None:
    await run(state, "invite_people")
    await run(state, "set_role", READER, "editor")
    await run(state, "remove_member", EDITOR)

    assert [(m.name, m.role) for m in state.people] == [
        ("Jo F.", "owner"),
        ("Aiko R.", "editor"),
    ]


async def test_the_last_owner_stays(state) -> None:
    await run(state, "invite_people")

    sent = await run(state, "set_role", OWNER, "reader")

    assert text("projects.refused.last_owner") in str(sent)
    assert state.people[0].role == "owner"


@pytest.mark.parametrize("role", ["admin", "", None])
async def test_an_invented_role_is_refused(state, projects, role) -> None:
    await run(state, "invite_people")

    with pytest.raises(ValueError, match="valid Role"):
        await run(state, "set_role", READER, role)

    assert (await projects.open(READER, "pump-station")).role == "reader"


async def test_a_project_is_deleted_after_its_name_is_typed(state) -> None:
    await run(state, "invite_people")
    await run(state, "ask_to_delete")
    await run(state, "delete", {"name": "Pump"})
    assert state.name_error == text("projects.refused.wrong_name")
    assert state.dialog == "delete"

    sent = await run(state, "delete", {"name": "Pump station"})
    assert text("projects.deleted", name="Pump station") in str(sent)
    assert (state.projects, state.dialog) == ([], "")


async def test_closing_a_dialog_forgets_its_problems(state) -> None:
    await run(state, "invite_people")
    await run(state, "invite", {"email": "nobody@x.test", "role": "reader"})
    await run(state, "close")

    assert (state.dialog, state.chosen, state.email_error) == ("", "", "")


async def test_nothing_happens_without_a_session(state, signed_in, projects) -> None:
    await run(state, "invite_people")
    signed_in.user_id = 0

    for name, args in {
        "invite": ({"email": "4@x.test", "role": "reader"},),
        "set_role": (READER, "owner"),
        "remove_member": (READER,),
        "delete": ({"name": "Pump station"},),
    }.items():
        assert "/login" in str(await run(state, name, *args)), name

    assert len(await projects.team(OWNER)) == 3


async def test_a_failure_says_that_nothing_changed(
    state, projects, monkeypatch
) -> None:
    async def broken(*_: object) -> None:
        raise OSError("no connection")

    monkeypatch.setattr(projects, "remove_member", broken)
    await run(state, "invite_people")

    sent = await run(state, "remove_member", READER)

    assert text("error.save") in str(sent)
    assert len(state.people) == 3
