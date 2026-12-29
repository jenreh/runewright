"""Only members reach a project, and only owners manage it."""

from datetime import UTC, datetime, timedelta

import pytest
from runewright_projects.backend.models import (
    ProjectNotFoundError,
    ProjectRefusedError,
    Refusal,
    Role,
)

from tests.support.projects import EDITOR, OWNER, READER, STRANGER


async def test_the_creator_owns_the_project(projects, new_project) -> None:
    slug = await projects.create(OWNER, new_project("Pump station"))

    project = await projects.open(OWNER, slug)

    assert (project.slug, project.name) == ("pump-station", "Pump station")
    assert len(project.questions) == 5
    assert project.questions[0] == "Which machines stand in room 0?"
    assert (project.role, project.profile) == (Role.OWNER, "local")
    assert project.languages == ["en"]


async def test_two_projects_with_one_name_have_two_addresses(
    projects, new_project
) -> None:
    slugs = [await projects.create(user, new_project()) for user in (OWNER, STRANGER)]

    assert slugs == ["pump-station", "pump-station-2"]


async def test_a_person_sees_only_their_projects(projects, slug, new_project) -> None:
    await projects.create(STRANGER, new_project("Other"))

    assert [p.name for p in await projects.mine(READER)] == ["Pump station"]
    assert [p.name for p in await projects.mine(STRANGER)] == ["Other"]
    assert {m.project for m in await projects.team(STRANGER)} == {"other"}


async def test_the_project_that_was_open_last_comes_first(
    projects, slug, new_project, clock
) -> None:
    other = await projects.create(OWNER, new_project("Other"))
    for opened in (other, slug):
        clock.forward(1)
        await projects.arrive(OWNER, opened, "workbench")

    assert [p.slug for p in await projects.mine(OWNER)] == [slug, other]


async def test_the_team_says_which_page_a_person_has_open(
    projects, slug, clock
) -> None:
    await projects.arrive(READER, slug, "documents")
    assert [m.open_page for m in await projects.team(OWNER)] == ["", "", "documents"]

    clock.forward(61)
    assert [m.open_page for m in await projects.team(OWNER)] == ["", "", ""]


async def test_the_team_says_since_when_a_person_is_in_it(projects, slug) -> None:
    joined = [m.joined for m in await projects.team(OWNER)]

    assert all(datetime.now(UTC) - each < timedelta(minutes=1) for each in joined)


async def test_the_team_has_names_and_roles(projects, slug, users) -> None:
    team = await projects.team(READER)

    assert [(m.name, m.role) for m in team] == [
        ("Jo F.", "owner"),
        ("Lena K.", "editor"),
        ("Aiko R.", "reader"),
    ]

    del users.users[EDITOR]  # an administrator deleted the account
    assert [m.name for m in await projects.team(READER)] == ["Jo F.", "Aiko R."]


ACTIONS = {
    "open": lambda p, user, slug: p.open(user, slug),
    "arrive": lambda p, user, slug: p.arrive(user, slug, "workbench"),
    "invite": lambda p, user, slug: p.invite(user, slug, "4@x.test", Role.READER),
    "set_role": lambda p, user, slug: p.set_role(user, slug, READER, Role.EDITOR),
    "remove_member": lambda p, user, slug: p.remove_member(user, slug, READER),
    "delete": lambda p, user, slug: p.delete(user, slug, "Pump station"),
}


@pytest.mark.parametrize("action", ACTIONS)
async def test_a_foreign_project_looks_like_none(projects, slug, action) -> None:
    messages = []
    for address in (slug, "no-such-project"):
        with pytest.raises(ProjectNotFoundError) as error:
            await ACTIONS[action](projects, STRANGER, address)
        messages.append(str(error.value))

    assert messages[0] == messages[1]


@pytest.mark.parametrize("person", [EDITOR, READER])
@pytest.mark.parametrize("action", ["invite", "set_role", "remove_member", "delete"])
async def test_only_an_owner_manages_a_project(projects, slug, action, person) -> None:
    before = await projects.team(OWNER)

    with pytest.raises(ProjectNotFoundError):
        await ACTIONS[action](projects, person, slug)

    assert await projects.team(OWNER) == before


async def test_an_owner_changes_and_removes_members(projects, slug) -> None:
    await projects.set_role(OWNER, slug, READER, Role.EDITOR)
    await projects.remove_member(OWNER, slug, EDITOR)

    team = {m.user_id: m.role for m in await projects.team(OWNER)}
    assert team == {OWNER: "owner", READER: "editor"}


async def test_a_role_needs_a_member(projects, slug) -> None:
    for change in (
        projects.set_role(OWNER, slug, STRANGER, Role.OWNER),
        projects.remove_member(OWNER, slug, STRANGER),
    ):
        with pytest.raises(ProjectRefusedError) as error:
            await change
        assert error.value.reason is Refusal.UNKNOWN_PERSON


@pytest.mark.parametrize(
    ("email", "reason"),
    [
        ("nobody@x.test", Refusal.UNKNOWN_PERSON),
        ("2@x.test", Refusal.ALREADY_MEMBER),
    ],
)
async def test_an_invitation_can_be_refused(projects, slug, email, reason) -> None:
    with pytest.raises(ProjectRefusedError) as error:
        await projects.invite(OWNER, slug, email, Role.READER)

    assert error.value.reason is reason


async def test_a_blocked_account_cannot_be_invited(projects, slug, users) -> None:
    users.users[STRANGER].is_active = False

    with pytest.raises(ProjectRefusedError) as error:
        await projects.invite(OWNER, slug, "4@x.test", Role.READER)

    assert error.value.reason is Refusal.UNKNOWN_PERSON


async def test_a_project_keeps_one_owner(projects, slug) -> None:
    for change in (
        projects.set_role(OWNER, slug, OWNER, Role.READER),
        projects.remove_member(OWNER, slug, OWNER),
    ):
        with pytest.raises(ProjectRefusedError) as error:
            await change
        assert error.value.reason is Refusal.LAST_OWNER

    await projects.set_role(OWNER, slug, EDITOR, Role.OWNER)
    await projects.remove_member(OWNER, slug, OWNER)
    assert [m.user_id for m in await projects.team(EDITOR)] == [EDITOR, READER]


async def test_the_name_is_typed_to_delete_a_project(projects, slug) -> None:
    with pytest.raises(ProjectRefusedError) as error:
        await projects.delete(OWNER, slug, "pump station")
    assert error.value.reason is Refusal.WRONG_NAME

    await projects.delete(OWNER, slug, " Pump station ")

    assert await projects.mine(OWNER) == []
    assert await projects.team(READER) == []


async def test_two_people_see_each_other(projects, slug, clock) -> None:
    await projects.arrive(OWNER, slug, "workbench")
    clock.forward(40)

    here = await projects.arrive(READER, slug, "documents")
    assert [(v.user_id, v.name, v.page) for v in here] == [
        (OWNER, "Jo F.", "workbench"),
        (READER, "Aiko R.", "documents"),
    ]

    clock.forward(30)  # the owner has not reported for 70 seconds
    here = await projects.arrive(READER, slug, "runs")
    assert [(v.name, v.page) for v in here] == [("Aiko R.", "runs")]
