"""A person starts runs, follows them and decides how much they may cost."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest
from playwright.sync_api import Locator, Page, expect

from tests.browser.steps import open_project, upload
from tests.support.documents import pdf

pytestmark = pytest.mark.browser

type SignIn = Callable[[str], Page]

_RUN_MS = 30_000


# A text that is the same on all pages would be a header for the reader.
_FACTS = (
    "feeds the cooling circuit",
    "is checked every week",
    "moves the water of the tank",
    "starts when the level is high",
    "has a spare part in the store",
    "stops when the door is open",
    "runs at night",
    "was built last year",
    "needs new oil",
    "has two sensors",
)


@pytest.fixture
def manual(tmp_path: Path) -> Path:
    """Ten pages with one pump each. The stand-in needs seconds for them."""
    pages = (
        f"The pump P-{number} stands in room R-{number} and {fact}."
        for number, fact in enumerate(_FACTS, start=1)
    )
    return pdf(tmp_path / "Pump manual.pdf", *pages)


def _prepare(page: Page, name: str, manual: Path) -> None:
    open_project(page, name)
    upload(page, manual)
    expect(page.get_by_role("listitem").filter(has_text="10 passages")).to_be_visible()


def _start(page: Page, kind: str) -> None:
    page.get_by_role("button", name="New analysis").click()
    dialog = page.get_by_role("dialog", name="New analysis")
    expect(dialog.get_by_role("radio", name=kind)).to_be_checked()
    dialog.get_by_role("button", name="Start", exact=True).click()


def _title(page: Page) -> Locator:
    return page.get_by_role("heading", level=1)


def _spent(dialog: Locator) -> float:
    """Return what the run has cost, which depends on when it was paused."""
    cost = re.search(r"\$(\d+\.\d\d)", dialog.inner_text())
    assert cost, "the dialog says what the run has cost"
    return float(cost[1])


def test_a_version_is_drafted_and_then_tested(sign_in: SignIn, manual: Path) -> None:
    jo = sign_in("Jo")
    _prepare(jo, "Lighthouse", manual)
    jo.get_by_role("link", name="Runs").click()
    expect(jo.get_by_text("Nothing has run yet")).to_be_visible()

    _start(jo, "Look for new types")
    expect(_title(jo)).to_have_text("Looking for new types")
    # A worker does one run after the other, so it can take a moment.
    expect(jo.locator("mark").first).to_contain_text("P-", timeout=_RUN_MS)
    expect(_title(jo)).to_have_text("Version 0.1.0 is drafted", timeout=_RUN_MS)
    with jo.expect_download() as download:
        jo.get_by_role("button", name="Download").click()
    assert "LOCATED_IN" in download.value.path().read_text(encoding="utf-8")

    _start(jo, "Read the documents")
    expect(_title(jo)).to_have_text("Testing version 0.1.0")
    expect(jo.get_by_text("Allowed relation, saved")).to_be_visible(timeout=_RUN_MS)
    expect(_title(jo)).to_have_text("Version 0.1.0 is tested", timeout=_RUN_MS)
    quotes = jo.get_by_role("row", name="Exact quotes")
    expect(quotes).to_contain_text("100%")
    expect(quotes).to_contain_text("met")
    expect(jo.get_by_role("link", name="Draft of 0.1.0")).to_be_visible()


def test_a_run_goes_on_without_a_browser(sign_in: SignIn, manual: Path) -> None:
    jo = sign_in("Jo")
    _prepare(jo, "Submarine", manual)
    jo.get_by_role("button", name="Start a run").click()
    jo.get_by_role("button", name="Start", exact=True).click()
    expect(_title(jo)).to_have_text("Looking for new types")
    jo.context.close()

    again = sign_in("Jo")
    again.get_by_role("link", name="Submarine").click()
    dock = again.get_by_role("contentinfo", name="Current run")
    expect(dock).to_contain_text("Version 0.1.0 is drafted", timeout=_RUN_MS)
    dock.get_by_role("button", name="Open run").click()
    expect(_title(again)).to_have_text("Version 0.1.0 is drafted")


def test_a_person_pauses_a_run_and_a_limit_stops_it(
    sign_in: SignIn, manual: Path
) -> None:
    jo = sign_in("Jo")
    _prepare(jo, "Greenhouse", manual)
    jo.get_by_role("link", name="Runs").click()
    _start(jo, "Look for new types")

    # Before the first passage nothing was spent, and any limit would be right.
    expect(jo.locator("mark").first).to_be_visible(timeout=_RUN_MS)
    jo.get_by_role("button", name="Pause").click()
    expect(_title(jo)).to_have_text(
        "The search for new types is paused", timeout=_RUN_MS
    )
    jo.get_by_role("button", name="Change the limit").click()
    limit = jo.get_by_label("Limit in dollars")
    limit.fill("0.01")
    jo.get_by_role("button", name="Save the limit").click()
    expect(jo.get_by_text("The limit must be higher")).to_be_visible()
    just_above = _spent(jo.get_by_role("dialog")) + 0.01
    limit.fill(f"{just_above:.2f}")
    jo.get_by_role("button", name="Save the limit").click()
    expect(limit).to_have_count(0)

    jo.get_by_role("link", name="Documents").click()
    dock = jo.get_by_role("contentinfo", name="Current run")
    dock.get_by_role("button", name="Resume").click()
    stopped = f"Stopped at your limit of ${just_above:.2f}"
    expect(dock).to_contain_text(stopped, timeout=_RUN_MS)
    dock.get_by_role("button", name="Raise the limit").click()
    limit.fill("5")
    jo.get_by_role("button", name="Save the limit").click()
    expect(dock).to_contain_text("Version 0.1.0 is drafted", timeout=_RUN_MS)
