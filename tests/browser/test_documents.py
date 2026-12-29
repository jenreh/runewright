"""A person adds documents to a project and looks at them."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest
from playwright.sync_api import Locator, Page, Route, expect

from tests.browser.steps import fill_in_project, finish_project
from tests.support.documents import PUMP, manual, one_of_each, pdf, powerpoint

pytestmark = pytest.mark.browser

type SignIn = Callable[[str], Page]


def _open_project(page: Page, name: str) -> None:
    fill_in_project(page, name)
    finish_project(page, name)
    page.get_by_role("link", name=name).click()
    page.wait_for_url("**/documents")


def _upload(page: Page, *files: Path) -> None:
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Upload").click()
    chooser.value.set_files(list(files))


def _row(page: Page, name: str) -> Locator:
    return page.get_by_role("listitem").filter(has_text=name)


def test_every_type_of_document_has_a_preview(sign_in: SignIn, tmp_path: Path) -> None:
    jo = sign_in("Jo")
    _open_project(jo, "Boiler")
    _upload(jo, *one_of_each(tmp_path).values())
    preview = jo.get_by_role("region", name="Preview")

    shown = {
        "manual.pdf": preview.get_by_role("img", name="manual.pdf, 1"),
        "report.docx": preview.get_by_text(PUMP),
        "list.xlsx": preview.locator("canvas").first,
        "talk.pptx": preview.get_by_text("Pump unit 1"),
        "parts.csv": preview.get_by_text("Shaft;2"),
        "page.html": preview.frame_locator("iframe").get_by_text(PUMP),
        "photo.png": preview.get_by_role("img", name="photo.png"),
    }
    for name, content in shown.items():
        jo.get_by_role("button", name=name).first.click()
        expect(preview.get_by_role("heading", name=name)).to_be_visible()
        expect(content).to_be_visible()
        expect(preview.get_by_role("status")).to_have_count(0)


def test_a_document_that_takes_long_shows_that_it_is_opening(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    _open_project(jo, "Icebreaker")
    files = one_of_each(tmp_path)
    _upload(jo, *(files[type_] for type_ in ("image", "pdf", "powerpoint", "word")))
    expect(_row(jo, "report.docx")).to_be_visible()
    preview = jo.get_by_role("region", name="Preview")
    expect(preview.get_by_role("img", name="photo.png")).to_be_visible()

    held: list[Route] = []
    jo.route("**/file", held.append)
    waiting = preview.get_by_role("status", name="The document is opening")
    lines = waiting.locator(".mantine-Skeleton-root").first
    for name in ("manual.pdf", "talk.pptx", "report.docx"):
        with jo.expect_request("**/file"):
            jo.get_by_role("button", name=name).first.click()
        expect(preview.get_by_role("heading", name=name)).to_be_visible()
        expect(lines).to_be_visible()
        # As high as a page, so nothing jumps when the page is there.
        sheet = waiting.bounding_box()
        assert sheet
        assert sheet["height"] / sheet["width"] == pytest.approx(1.41, abs=0.02)
        held.pop().continue_()
        expect(waiting).to_have_count(0)

    assert jo.workers, "a page of a PDF is drawn in the background"


def test_the_drop_area_always_has_the_same_height(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 900})
    _open_project(jo, "Gearbox")
    area = jo.get_by_text("Drop files here").locator("..")

    def height() -> float:
        return area.evaluate("it => it.getBoundingClientRect().height")

    assert height() == 143
    files = one_of_each(tmp_path)
    _upload(jo, files.pop("pdf"))
    expect(_row(jo, "manual.pdf")).to_contain_text("2 pages")
    assert height() == 143
    _upload(jo, *files.values())
    expect(jo.get_by_role("button", name="All 7")).to_be_visible()
    assert height() == 143


def test_a_wrong_or_known_file_is_refused(sign_in: SignIn, tmp_path: Path) -> None:
    jo = sign_in("Jo")
    _open_project(jo, "Conveyor")
    manual = pdf(tmp_path / "manual.pdf")
    _upload(jo, manual)
    expect(_row(jo, "manual.pdf")).to_contain_text("1 page, 1 passage")

    _upload(jo, manual)
    expect(jo.get_by_text("The project already has this file.")).to_be_visible()

    _upload(jo, powerpoint(tmp_path / "talk.pptx").rename(tmp_path / "talk.pdf"))
    expect(jo.get_by_text("its ending does not fit its content")).to_be_visible()
    expect(jo.get_by_role("button", name="All 1")).to_be_visible()


def test_the_page_map_opens_a_page_of_a_long_document(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    _open_project(jo, "Turbine")
    _upload(jo, pdf(tmp_path / "long.pdf", *[f"{PUMP} {n}" for n in range(400)]))
    expect(_row(jo, "long.pdf")).to_contain_text("400 pages")

    page_map = jo.get_by_role("button", name="Page map of long.pdf")
    bars = page_map.locator(".rw-page-map-ticks").get_attribute("d")
    assert bars
    assert bars.count("M") == 100, "each bar stands for four pages"
    box = page_map.bounding_box()
    assert box
    page_map.click(position={"x": box["width"] / 2, "y": box["height"] / 2})
    controls = jo.get_by_role("region", name="Preview").get_by_label("Pages and zoom")
    expect(controls).to_contain_text(re.compile(r"(199|200|201) of 400"))

    page_map.press("ArrowRight")
    jo.wait_for_url(re.compile(r"page=20[0-2]$"))
    number = jo.url.rpartition("=")[2]
    jo.reload()
    expect(controls).to_contain_text(f"{number} of 400")

    here = page_map.locator(".rw-page-map-here")
    for page, bar in ((400, "M99.5 "), (397, "M99.5 "), (396, "M98.5 ")):
        jo.goto(re.sub(r"page=\d+", f"page={page}", jo.url))
        expect(controls).to_contain_text(f"{page} of 400")
        expect(here).to_have_attribute("d", re.compile(f"^{bar}"))


def test_all_pages_stand_beside_the_preview(sign_in: SignIn, tmp_path: Path) -> None:
    jo = sign_in("Jo")
    _open_project(jo, "Dryer")
    _upload(jo, manual(tmp_path / "manual.pdf", 60))
    expect(_row(jo, "manual.pdf")).to_contain_text("60 pages, 2 tables, 2 figures")

    strip = jo.get_by_role("region", name="Preview").get_by_label("Pages", exact=True)
    pages = strip.get_by_role("button")
    expect(pages).to_have_count(60)
    boxes = [pages.nth(n).locator(".rw-sketch-boxes") for n in range(4)]
    table, mountains = re.compile(r"M22 \d+ V"), re.compile(r"M8 \d+ L24")
    expect(boxes[0]).to_have_attribute("d", "")
    expect(boxes[1]).to_have_attribute("d", table)
    expect(boxes[2]).to_have_attribute("d", mountains)
    expect(boxes[3]).to_have_attribute("d", table)
    expect(boxes[3]).to_have_attribute("d", mountains)

    first, last = (strip.get_by_role("button", name=f"Page {n}") for n in ("1", "60"))
    expect(last).not_to_be_in_viewport()
    strip.hover()
    jo.mouse.wheel(0, 10_000)
    expect(last).to_be_in_viewport()
    last.click()
    expect(last).to_have_attribute("aria-pressed", "true")
    last.press("Home")
    jo.wait_for_url(re.compile(r"page=1$"))
    expect(first.first).to_be_in_viewport()
    expect(first.first).to_be_focused()


def _top(sheet: Locator) -> float:
    """How far a page is below the upper edge of the preview."""
    return sheet.evaluate(
        """it => it.getBoundingClientRect().top
            - it.closest(".rw-preview-content").getBoundingClientRect().top"""
    )


def test_the_preview_scrolls_through_all_pages(sign_in: SignIn, tmp_path: Path) -> None:
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 900})
    _open_project(jo, "Excavator")
    _upload(jo, manual(tmp_path / "manual.pdf", 60))
    expect(_row(jo, "manual.pdf")).to_contain_text("60 pages")
    preview = jo.get_by_role("region", name="Preview")
    content = preview.locator(".rw-preview-content")
    controls = preview.get_by_label("Pages and zoom")
    sheets = content.locator(".rw-paper")
    expect(sheets).to_have_count(60)

    height = sheets.first.evaluate("it => it.offsetHeight")
    content.hover()
    for number in (2, 3, 4):
        jo.mouse.wheel(0, height)
        expect(controls).to_contain_text(f"{number} of 60")
        page = content.get_by_role("img", name=f"manual.pdf, {number}", exact=True)
        expect(page).to_be_in_viewport()
    strip = preview.get_by_label("Pages", exact=True)
    here = strip.get_by_role("button", name="Page 4", exact=True)
    expect(here).to_have_attribute("aria-pressed", "true")
    jo.wait_for_url(re.compile(r"page=4$"))

    # The answers of the server come later and must not pull the page back.
    place = content.evaluate("it => it.scrollTop")
    jo.wait_for_timeout(600)
    assert content.evaluate("it => it.scrollTop") == place

    assert _top(sheets.nth(3)) != pytest.approx(14, abs=2)
    here.click()
    jo.wait_for_timeout(300)
    assert _top(sheets.nth(3)) == pytest.approx(14, abs=2), "its beginning is visible"

    controls.get_by_role("button", name="Next page").click()
    expect(controls).to_contain_text("5 of 60")
    assert _top(sheets.nth(4)) == pytest.approx(14, abs=2)
    controls.get_by_role("button", name="Zoom out").click()
    expect(controls).to_contain_text("75%")
    jo.wait_for_timeout(300)
    assert _top(sheets.nth(4)) == pytest.approx(14, abs=2)
    expect(controls).to_contain_text("5 of 60")

    jo.mouse.move(0, 0)
    content.hover()
    jo.mouse.wheel(0, 100_000)
    expect(controls).to_contain_text("60 of 60")
    expect(content.get_by_role("img", name="manual.pdf, 60")).to_be_in_viewport()
    assert content.get_by_role("img").count() < 10, "only the near pages are drawn"

    jo.wait_for_url(re.compile(r"page=60$"))
    jo.reload()
    expect(content.get_by_role("img", name="manual.pdf, 60")).to_be_in_viewport()
    expect(controls).to_contain_text("60 of 60")


def test_the_preview_scrolls_through_all_slides(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 900})
    _open_project(jo, "Forklift")
    _upload(jo, powerpoint(tmp_path / "talk.pptx", 30))
    preview = jo.get_by_role("region", name="Preview")
    content = preview.locator(".rw-preview-content")
    controls = preview.get_by_label("Pages and zoom")
    expect(content.get_by_text("Pump unit 1", exact=True)).to_be_in_viewport()
    assert content.evaluate("it => it.scrollWidth - it.clientWidth") == 0

    content.hover()
    jo.mouse.wheel(0, 100_000)
    expect(controls).to_contain_text("30 of 30")
    expect(content.get_by_text("Pump unit 30", exact=True)).to_be_in_viewport()

    strip = preview.get_by_label("Pages", exact=True)
    strip.get_by_role("button", name="Page 28", exact=True).click()
    expect(controls).to_contain_text("28 of 30")
    expect(content.get_by_text("Pump unit 28", exact=True)).to_be_in_viewport()
    jo.wait_for_timeout(600)
    expect(controls).to_contain_text("28 of 30")

    for zoom in ("125%", "150%"):
        controls.get_by_role("button", name="Zoom in").click()
        expect(controls).to_contain_text(zoom)
    jo.wait_for_timeout(300)
    hidden = content.evaluate("it => it.scrollWidth - it.clientWidth")
    assert hidden > 100, "a large slide can be scrolled to its right edge"
    expect(controls).to_contain_text("28 of 30")


def test_a_document_is_read_again_and_deleted_in_its_row(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 960})
    _open_project(jo, "Boathouse")
    _upload(jo, manual(tmp_path / "manual.pdf", 4), pdf(tmp_path / "old.pdf"))
    row = _row(jo, "manual.pdf")
    expect(row).to_contain_text("2 tables")
    expect(_row(jo, "old.pdf")).to_contain_text("1 page")

    row.get_by_role("button", name="More for manual.pdf").click()
    again = jo.get_by_role("menuitem", name="Read again")
    # The values of Mantine. The narrow space of our theme made the menus tiny.
    expect(again).to_have_css("font-size", "14px")
    expect(again).to_have_css("padding-left", "12px")
    again.click()
    expect(row).to_contain_text(re.compile("Waiting to be read|Is being read"))
    expect(row).to_contain_text("2 tables", timeout=15_000)

    _row(jo, "old.pdf").get_by_role("button", name="More for old.pdf").click()
    jo.get_by_role("menuitem", name="Delete the document").click()
    dialog = jo.get_by_role("dialog", name="Delete old.pdf?")
    dialog.get_by_role("button", name="Delete the document").click()
    expect(jo.get_by_text("old.pdf is deleted")).to_be_visible()
    expect(_row(jo, "old.pdf")).to_have_count(0)


def test_a_click_anywhere_in_a_row_opens_the_document(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 960})
    _open_project(jo, "Ferry")
    files = one_of_each(tmp_path)
    _upload(jo, files["image"], files["pdf"])
    photo, manual_ = _row(jo, "photo.png"), _row(jo, "manual.pdf")
    expect(manual_).to_contain_text("2 pages")
    heading = jo.get_by_role("region", name="Preview").get_by_role("heading")
    size = manual_.bounding_box()
    assert size

    between = {"x": size["width"] * 0.6, "y": size["height"] / 2}
    for place in (between, {"x": 6, "y": 6}):
        manual_.click(position=place)
        expect(heading).to_have_text("manual.pdf")
        photo.click(position=place)
        expect(heading).to_have_text("photo.png")
    manual_.click(position=between)
    expect(heading).to_have_text("manual.pdf")
    # The layer of the row lies above the text, which Playwright would refuse.
    photo.get_by_text("Not read, please check").click(force=True)
    expect(heading).to_have_text("photo.png")


def test_the_buttons_in_a_row_do_not_open_the_document(
    sign_in: SignIn, tmp_path: Path
) -> None:
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 960})
    _open_project(jo, "Harbor")
    files = one_of_each(tmp_path)
    _upload(jo, files["image"], files["pdf"])
    photo, manual_ = _row(jo, "photo.png"), _row(jo, "manual.pdf")
    expect(manual_).to_contain_text("2 pages")
    heading = jo.get_by_role("region", name="Preview").get_by_role("heading")
    photo.get_by_role("button", name="photo.png").first.click()
    expect(heading).to_have_text("photo.png")

    manual_.get_by_role("button", name="Confirm the subject").click()
    dialog = jo.get_by_role("dialog")
    expect(dialog).to_be_visible()
    jo.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    manual_.get_by_role("button", name="More for manual.pdf").click()
    jo.get_by_role("menuitem", name="Correct the subject").click()
    expect(dialog).to_be_visible()
    jo.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(heading).to_have_text("photo.png")

    page_map = manual_.get_by_role("button", name="Page map of manual.pdf")
    bars = page_map.bounding_box()
    assert bars
    page_map.click(position={"x": bars["width"] * 0.75, "y": 40})
    expect(heading).to_have_text("manual.pdf")
    expect(jo).to_have_url(re.compile("page=2"))


def _lines(text: Locator) -> int:
    """How many lines of a text are visible."""
    return text.evaluate(
        "it => Math.round(it.clientHeight / parseFloat(getComputedStyle(it).lineHeight))"
    )


def test_a_long_name_has_two_lines_and_a_popover(
    sign_in: SignIn, tmp_path: Path
) -> None:
    long_name = f"{'_'.join(['operating_instructions'] * 10)}.pdf"
    jo = sign_in("Jo")
    jo.set_viewport_size({"width": 1440, "height": 960})
    _open_project(jo, "Elevator")
    _upload(jo, pdf(tmp_path / long_name), powerpoint(tmp_path / "talk.pptx"))
    long_row, short_row = _row(jo, long_name), _row(jo, "talk.pptx")
    expect(short_row).to_be_visible()

    long_row.get_by_role("button").first.click()
    preview = jo.get_by_role("region", name="Preview")
    title = preview.get_by_role("heading", name=long_name)
    assert [_lines(long_row.locator("strong")), _lines(title)] == [2, 2]

    full_name = jo.get_by_role("tooltip")
    for place in (long_row.locator("strong"), title):
        place.hover()
        expect(full_name).to_have_text(long_name)
        jo.mouse.move(0, 0)
        expect(full_name).to_have_count(0)

    short_row.locator("strong").hover()
    jo.wait_for_timeout(600)
    expect(full_name).to_have_count(0)
