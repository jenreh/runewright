"""The page Documents has the parts of section 4.2 of the UI spec."""

from pathlib import Path

import pytest
import runewright_documents
from runewright_documents.backend.filetype import MEDIA_TYPES
from runewright_documents.components.documents_page import documents_page_content
from runewright_documents.components.upload import drop_area, upload_button
from runewright_documents.components.viewer import PACKAGES
from runewright_ui.texts import text

PAGE = str(documents_page_content())
SCRIPTS = Path(runewright_documents.__file__).parent / "components"


@pytest.mark.parametrize(
    "key",
    [
        "documents.title",
        "documents.upload",
        "documents.drop",
        "documents.drop_hint",
        "documents.none_title",
        "documents.none_to_check",
        "documents.more",
        "documents.confirm",
        "documents.subject_edit",
        "documents.delete",
        "documents.read_again",
        "preview.page",
        "preview.read",
        "preview.previous",
        "preview.next",
        "preview.zoom_in",
        "preview.zoom_out",
        "preview.nothing_read",
        "preview.not_read_yet",
        "preview.none",
        "preview.no_box",
        "preview.kind.table",
    ],
)
def test_the_page_has_all_parts(key: str) -> None:
    assert text(key) in PAGE


def test_only_the_types_that_the_server_takes_can_be_chosen() -> None:
    for place in (upload_button(), drop_area()):
        limits = str(place._get_all_hooks())
        for ending, media_type in MEDIA_TYPES.items():
            assert f'"{ending}"' in limits
            assert media_type in limits
        assert "max_bytes" in limits, "a host builds the page without settings"


def test_a_reader_sees_no_button_that_changes_something() -> None:
    """Each of these parts is only there if the role allows it."""
    for part in (
        "documents.upload",
        "documents.drop",
        "documents.delete",
        "documents.read_again",
    ):
        before = PAGE[: PAGE.index(f'"{text(part)}"')]
        assert "can_edit_rx_state_" in before


def test_the_row_and_the_preview_have_the_same_menu() -> None:
    for event in ("ask_for_subject", "read_again", "ask_to_delete"):
        # The row also has a button for the subject.
        expected = 3 if event == "ask_for_subject" else 2
        assert PAGE.count(f"edit_state.{event}") == expected, event


def test_the_whole_row_opens_the_document() -> None:
    """Screen readers and the keyboard use the button with the name."""
    layer = PAGE[PAGE.index('"rw-document-layer"') - 700 :][:1400]

    assert "preview_state.open_document" in layer
    assert '"aria-hidden":true' in layer


def test_the_page_map_and_the_marked_row_follow_the_open_document() -> None:
    assert "PageMap" in PAGE
    assert "document_id_rx_state_" in PAGE
    assert "opens the page at the point you press" in PAGE


def test_the_width_of_the_map_reaches_the_drawing() -> None:
    """Reflex takes a value that a component does not know for a style."""
    page_map = PAGE[PAGE.index("jsx(PageMap,") :][:1200]

    assert "width:row_rx_state_" in page_map


def test_the_page_asks_more_often_while_something_is_read() -> None:
    assert "seconds:" in PAGE
    seconds = PAGE[PAGE.index("seconds:") :][:400]
    assert "is_reading_rx_state_" in seconds
    assert seconds.index("3") < seconds.index("20")


def test_the_subject_is_sent_with_the_name_that_the_event_reads() -> None:
    assert 'name:"subject"' in PAGE
    assert "subject_error_rx_state_" in PAGE


def test_the_viewers_have_exact_versions() -> None:
    """A new version of a viewer can change how every document looks."""
    for package in PACKAGES:
        assert package.rpartition("@")[2].replace(".", "").isdigit()


def test_a_web_page_runs_no_script_and_loads_nothing() -> None:
    script = (SCRIPTS / "preview_simple.jsx").read_text(encoding="utf-8")

    assert 'sandbox=""' in script
    assert "default-src 'none'" in script


def test_the_pdf_viewer_takes_nothing_from_other_servers() -> None:
    """Without these two values the library asks a server on the internet."""
    script = (SCRIPTS / "preview_pdf.jsx").read_text(encoding="utf-8")

    assert "pdfium.wasm?url" in script
    assert "fontFallback: null" in script


def test_nobody_reads_that_nothing_was_read_before_the_records_are_there() -> None:
    before = PAGE[: PAGE.index(f'"{text("preview.not_read_yet")}"')]

    assert "is_opening_rx_state_" in before[-3000:]


def test_nobody_reads_that_no_document_is_open_before_the_list_is_there() -> None:
    before = PAGE[: PAGE.index(f'"{text("preview.none")}"')]

    assert "is_loading_rx_state_" in before[-1500:]
