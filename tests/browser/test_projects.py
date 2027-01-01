"""Two people work in a project, and a third one cannot see it."""

from collections.abc import Callable

import pytest
from playwright.sync_api import Page, expect

from tests.browser.steps import fill_in_project, finish_project

pytestmark = pytest.mark.browser

type SignIn = Callable[[str], Page]


def test_two_people_see_each_other_in_a_project(sign_in: SignIn) -> None:
    jo = sign_in("Jo")
    fill_in_project(jo, "Pump station")
    finish_project(jo, "Pump station")

    jo.get_by_role("button", name="Invite people").click()
    jo.get_by_role("combobox", name="Project").click()
    jo.get_by_role("option", name="Pump station").click()
    jo.get_by_label("Email address of the account").fill("lena@example.test")
    jo.get_by_role("button", name="Invite the person").click()
    expect(jo.get_by_role("combobox", name="Role of Lena")).to_have_value("Reader")

    # From here on, the test decides how fast time goes by for Jo.
    jo.clock.install()
    jo.goto("/p/pump-station/ontology")
    expect(jo.get_by_text("Ontology will be here")).to_be_visible()

    lena = sign_in("Lena")
    lena.get_by_role("button", name="Invite people").click()
    # appkit's dialog about passkeys can still be on its way out.
    people = lena.get_by_role("dialog", name="Invite people")
    expect(people).to_contain_text("jo@example.test")
    expect(lena.get_by_role("button", name="Delete Pump station")).to_have_count(0)
    lena.keyboard.press("Escape")
    lena.get_by_role("link", name="Pump station").click()
    expect(lena.get_by_role("button", name="Start a run")).to_have_count(0)
    lena.get_by_role("link", name="Documents").click()
    lena.wait_for_url("**/documents")
    lena.get_by_role("button", name="1 other here").click()
    expect(lena.get_by_role("menu")).to_contain_text("JoOntology")

    # Jo does nothing, and the open page notices it.
    jo.clock.fast_forward(20_000)
    jo.get_by_role("button", name="1 other here").click()
    expect(jo.get_by_role("menu")).to_contain_text("LenaDocuments")


def test_the_cloud_needs_the_agreement_of_the_customer(sign_in: SignIn) -> None:
    jo = sign_in("Jo")
    fill_in_project(jo, "Chiller")
    jo.get_by_role("radio", name="Cloud").check()
    dialog = jo.get_by_role("dialog", name="New project")
    dialog.get_by_role("button", name="Create project").click()
    expect(jo.get_by_text("Confirm that the customer has agreed")).to_be_visible()

    jo.get_by_label("The customer has agreed that a hosted provider").check()
    finish_project(jo, "Chiller")
    jo.get_by_role("link", name="Chiller").click()
    jo.wait_for_url("**/p/chiller/documents")

    # A fast person does not lose letters in the project switch.
    jo.get_by_role("button", name="Switch the project").click()
    search = jo.get_by_placeholder("Find a project")
    search.press_sequentially("nothing like this")
    expect(jo.get_by_text("No project has this name")).to_be_visible()
    expect(search).to_have_value("nothing like this")


def test_a_stranger_does_not_learn_that_a_project_exists(sign_in: SignIn) -> None:
    jo = sign_in("Jo")
    fill_in_project(jo, "Secret plan")
    finish_project(jo, "Secret plan")

    aiko = sign_in("Aiko")
    expect(aiko.get_by_text("Nothing waits for you.")).to_be_visible()
    expect(aiko.get_by_text("Secret plan")).to_have_count(0)
    for address in ("/p/secret-plan/workbench", "/p/never-existed/workbench"):
        aiko.goto(address)
        expect(aiko.get_by_text("This project does not exist")).to_be_visible()
        expect(aiko.get_by_text("Secret plan")).to_have_count(0)


def test_a_project_is_deleted_only_with_its_name(sign_in: SignIn) -> None:
    jo = sign_in("Jo")
    fill_in_project(jo, "Old fan")
    finish_project(jo, "Old fan")

    jo.get_by_role("button", name="Invite people").click()
    jo.get_by_role("combobox", name="Project").click()
    jo.get_by_role("option", name="Old fan").click()
    jo.get_by_role("button", name="Delete Old fan").click()
    name = jo.get_by_label("Type the name of the project")
    name.fill("Old")
    jo.get_by_role("button", name="Delete the project").click()
    expect(jo.get_by_text("This is not the name of the project.")).to_be_visible()

    name.fill("Old fan")
    jo.get_by_role("button", name="Delete the project").click()
    expect(jo.get_by_role("link", name="Old fan")).to_have_count(0)
