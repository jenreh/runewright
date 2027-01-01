"""An administrator sets up models, and a person chooses one for a run."""

from collections.abc import Callable

import pytest
from playwright.sync_api import Locator, Page, expect

from tests.browser.steps import fill_in_project, finish_project, open_project

pytestmark = pytest.mark.browser

type SignIn = Callable[[str], Page]


def _choose(dialog: Locator, field: str, option: str) -> None:
    dialog.get_by_label(field, exact=True).click()
    dialog.page.get_by_role("option", name=option, exact=True).click()


def test_an_administrator_sets_up_a_model_for_the_cloud(sign_in: SignIn) -> None:  # noqa: PLR0915
    ada = sign_in("Ada")
    ada.get_by_role("button", name="Your account").click()
    ada.get_by_role("menuitem", name="Models").click()
    ada.wait_for_url("**/admin/models")
    own = ada.get_by_role("row", name="Own Gemma")
    expect(own).to_contain_text("Your own computers")
    expect(own).to_contain_text("Free")

    ada.get_by_role("button", name="Add a model").click()
    dialog = ada.get_by_role("dialog", name="Add a model")
    _choose(dialog, "Service", "OpenAI")
    # Anthropic also runs on Azure, so this waits for the places of OpenAI.
    expect(dialog.get_by_role("radio", name="OpenAI")).to_be_checked()
    dialog.get_by_role("radio", name="Azure").click()
    dialog.get_by_label("Resource").fill("contoso")
    dialog.get_by_label("Name of the model").fill("team-model")
    dialog.get_by_label("Key", exact=True).fill("not-a-real-key")
    dialog.get_by_role("button", name="Add a model").click()
    expect(dialog.get_by_text("This model has no list price.")).to_be_visible()

    # What was typed is still there, so only the prices are missing.
    dialog.get_by_label("Price for reading").fill("0.3")
    dialog.get_by_label("Price for writing").fill("1.25")
    dialog.get_by_role("button", name="Add a model").click()
    row = ada.get_by_role("row", name="team-model")
    expect(row).to_contain_text("Azure (contoso)")
    expect(row).to_contain_text("$0.30 / $1.25")
    expect(row).to_contain_text("Stored here")

    # The key is never sent back.
    row.get_by_role("button", name="Edit team-model").click()
    dialog = ada.get_by_role("dialog", name="Edit the model")
    expect(dialog.get_by_role("radio", name="Azure")).to_be_checked()
    expect(dialog.get_by_label("Resource")).to_have_value("contoso")
    expect(dialog.get_by_label("Key", exact=True)).to_have_value("")
    expect(dialog.get_by_text("A key is stored.")).to_be_visible()
    dialog.get_by_label("Title").fill("Team model")
    dialog.get_by_role("button", name="Save").click()
    row = ada.get_by_role("row", name="Team model")
    expect(row).to_contain_text("Stored here")

    # A project in the cloud offers both, and says who gets the documents.
    jo = sign_in("Jo")
    fill_in_project(jo, "Observatory")
    jo.get_by_role("radio", name="Cloud").check()
    jo.get_by_label("The customer has agreed that a hosted provider").check()
    finish_project(jo, "Observatory")
    jo.get_by_role("link", name="Observatory").click()
    jo.get_by_role("link", name="Runs").click()
    jo.get_by_role("button", name="New analysis").click()
    dialog = jo.get_by_role("dialog", name="New analysis")
    _choose(dialog, "Model", "Team model · Azure (contoso)")
    expect(dialog.get_by_text("are sent to Azure (contoso).")).to_be_visible()

    # The track of the switch covers its input, so this is a click on the track.
    switch = ada.get_by_label("Offer Team model for new runs")
    switch.click(force=True)
    expect(switch).not_to_be_checked()
    row.get_by_role("button", name="Remove").click()
    question = ada.get_by_role("dialog", name="Remove Team model?")
    question.get_by_role("button", name="Remove").click()
    expect(row).to_have_count(0)


def test_only_the_table_scrolls_in_a_small_window(sign_in: SignIn) -> None:
    ada = sign_in("Ada")
    ada.set_viewport_size({"width": 820, "height": 720})
    ada.get_by_role("button", name="Your account").click()
    ada.get_by_role("menuitem", name="Models").click()

    remove = ada.get_by_role("row", name="Own Gemma").get_by_role("button").last
    remove.scroll_into_view_if_needed()
    expect(remove).to_be_in_viewport(ratio=1)
    assert ada.evaluate("document.documentElement.scrollWidth") <= 820


def test_a_local_project_only_offers_own_models(sign_in: SignIn) -> None:
    jo = sign_in("Jo")
    open_project(jo, "Windmill")
    jo.get_by_role("link", name="Runs").click()
    jo.get_by_role("button", name="New analysis").click()
    dialog = jo.get_by_role("dialog", name="New analysis")

    expect(dialog.get_by_label("Model", exact=True)).to_have_value(
        "Own Gemma · own computer"
    )
    expect(dialog.get_by_text("stay on your own computers")).to_be_visible()


def test_nobody_else_sees_the_models(sign_in: SignIn) -> None:
    jo = sign_in("Jo")
    jo.get_by_role("button", name="Your account").click()
    expect(jo.get_by_role("menuitem", name="Sign out")).to_be_visible()
    expect(jo.get_by_role("menuitem", name="Models")).to_have_count(0)

    jo.goto("/admin/models")
    expect(jo.get_by_text("Own Gemma")).to_have_count(0)
    expect(jo.get_by_role("button", name="Add a model")).to_have_count(0)
