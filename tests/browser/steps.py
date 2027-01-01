"""Steps that several browser tests need."""

from pathlib import Path

from playwright.sync_api import Page, expect


def fill_in_project(page: Page, name: str) -> None:
    """Add five questions, and open the dialog for the rest."""
    question = page.get_by_label("A question the system must answer")
    for number in range(1, 6):
        question.fill(f"Which machines stand in room {number}?")
        question.press("Enter")
        expect(page.get_by_text(f"stand in room {number}?")).to_be_visible()
        expect(question).to_have_value("")
    page.get_by_role("button", name="Create project").click()
    page.get_by_role("dialog", name="New project").get_by_label("Name").fill(name)


def finish_project(page: Page, name: str) -> None:
    dialog = page.get_by_role("dialog", name="New project")
    dialog.get_by_role("button", name="Create project").click()
    expect(
        page.get_by_text("Project created. Add your documents next.")
    ).to_be_visible()
    expect(page.get_by_role("link", name=name)).to_contain_text("5 questions")


def open_project(page: Page, name: str) -> None:
    fill_in_project(page, name)
    finish_project(page, name)
    page.get_by_role("link", name=name).click()
    page.wait_for_url("**/documents")


def upload(page: Page, *files: Path) -> None:
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Upload").click()
    chooser.value.set_files(list(files))
