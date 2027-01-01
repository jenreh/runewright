"""A person switches the language, and the browser keeps the choice."""

from collections.abc import Callable

import pytest
from playwright.sync_api import Page, expect
from runewright_ui.texts import text

from tests.browser.steps import fill_in_project, finish_project

pytestmark = pytest.mark.browser

type SignIn = Callable[[str], Page]


def test_the_login_page_switches_without_a_session(base_url: str, page: Page) -> None:
    page.goto("/login")
    expect(page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()

    page.get_by_role("button", name="Deutsch").click()

    expect(page.get_by_role("button", name="Anmelden", exact=True)).to_be_visible()
    expect(page).to_have_title(text("login.title", "de"))
    page.reload()
    expect(page.get_by_role("button", name="Anmelden", exact=True)).to_be_visible()


def test_a_project_follows_the_chosen_language(sign_in: SignIn) -> None:
    aiko = sign_in("Aiko")
    fill_in_project(aiko, "Boiler room")
    finish_project(aiko, "Boiler room")
    aiko.goto("/p/boiler-room/documents")
    expect(aiko.get_by_text(text("documents.none", "en")).first).to_be_visible()

    aiko.get_by_role("button", name="Your account").click()
    aiko.get_by_role("menuitem", name="Deutsch").click()

    # The browser chooses the first text, the server has written the second one.
    expect(aiko.get_by_role("link", name=text("tab.documents", "de"))).to_be_visible()
    expect(aiko.get_by_text(text("documents.none", "de")).first).to_be_visible()

    aiko.goto("/projects")
    expect(aiko.get_by_text(text("projects.progress.created", "de"))).to_be_visible()
    aiko.get_by_role("button", name=text("frame.account", "de")).click()
    aiko.get_by_role("menuitem", name="English").click()
    expect(aiko.get_by_text(text("projects.progress.created", "en"))).to_be_visible()
