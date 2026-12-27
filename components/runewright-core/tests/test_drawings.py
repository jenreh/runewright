"""Drawings are invented here and written as PDF files."""

import sys
from pathlib import Path

import pymupdf
import pytest
from runewright.cli import app
from runewright.reading import read_documents
from typer.testing import CliRunner

TITLE_BLOCK = {
    "Drawing No": "M-1001",
    "Revision": "B",
    "Title": "Pump unit",
    "Scale": "1:5",
}


def _page(document: pymupdf.Document) -> pymupdf.Page:
    page = document.new_page(width=842, height=595)
    # line work, as every drawing has it
    for i in range(8):
        page.draw_line((40 + i * 30, 40), (40 + i * 30, 200))
    return page


def _text(page: pymupdf.Page, x: float, y: float, text: str) -> None:
    page.insert_text((x, y), text, fontsize=9)


def _grid(page: pymupdf.Page, x: float, y: float, rows: list[list[str]]) -> None:
    widths = [40, 120, 40]
    edges = [x + sum(widths[:i]) for i in range(len(widths) + 1)]
    for n in range(len(rows) + 1):
        page.draw_line((edges[0], y + n * 16), (edges[-1], y + n * 16))
    for edge in edges:
        page.draw_line((edge, y), (edge, y + len(rows) * 16))
    for n, row in enumerate(rows):
        for edge, cell in zip(edges, row, strict=False):
            _text(page, edge + 3, y + n * 16 + 12, cell)


def mechanical(
    path: Path,
    *,
    fields: dict[str, str] = TITLE_BLOCK,
    bottom_up: bool = False,
) -> Path:
    document = pymupdf.open()
    page = _page(document)
    _text(page, 60, 260, "All dimensions in mm, edges 0.5 x 45")
    header = ["Pos", "Description", "Qty"]
    parts = [["1", "Impeller IW-3", "1"], ["2", "Mechanical seal", "2"]]
    rows = [*parts[::-1], header] if bottom_up else [header, *parts]
    _grid(page, 560, 360, rows)
    # a label beside its value, and one with its value below it
    for n, (label, value) in enumerate(fields.items()):
        if n % 2:
            _text(page, 560, 470 + n * 26, f"{label}: {value}")
        else:
            _text(page, 560, 470 + n * 26, label)
            _text(page, 660, 470 + n * 26, value)
    document.save(path)
    return path


def floor_plan(path: Path) -> Path:
    document = pymupdf.open()
    page = _page(document)
    for x, number, name, area in (
        (100, "R-012", "Machine room", "48 m²"),
        (300, "R-105", "Control room", "20,5 m2"),
    ):
        _text(page, x, 300, number)
        _text(page, x, 312, name)
        _text(page, x, 324, area)
    _text(page, 600, 300, "3000")
    _text(page, 560, 500, "Drawing No: A-200")
    _text(page, 560, 520, "Building: B")
    _text(page, 560, 540, "Floor: Basement")
    document.save(path)
    return path


@pytest.fixture(params=["pypdfium2", "pymupdf"])
def library(request: pytest.FixtureRequest) -> str:
    return request.param


def _records(path: Path, library: str, **more) -> dict[str, list]:
    found: dict[str, list] = {}
    for record in read_documents([path], pdf_library=library, **more).records:
        found.setdefault(record.kind, []).append(record)
    return found


def test_the_title_block_is_read_into_fixed_fields(
    tmp_path: Path, library: str
) -> None:
    found = _records(mechanical(tmp_path / "pump.pdf"), library)

    [block] = found["title_block"]
    values = {name: f["value"] for name, f in block.data["fields"].items()}
    assert values == {
        "drawing_number": "M-1001",
        "revision": "B",
        "title": "Pump unit",
        "scale": "1:5",
    }
    assert block.page == 1
    assert "drawing_number: M-1001" in block.text


@pytest.mark.parametrize("bottom_up", [False, True])
def test_a_parts_list_is_a_table_of_the_assembly(
    tmp_path: Path, library: str, bottom_up: bool
) -> None:
    found = _records(mechanical(tmp_path / "pump.pdf", bottom_up=bottom_up), library)

    [parts] = found["parts_list"]
    assert parts.data["header"] == ["Pos", "Description", "Qty", "Assembly"]
    assert sorted(parts.data["rows"]) == [
        ["1", "Impeller IW-3", "1", "Pump unit"],
        ["2", "Mechanical seal", "2", "Pump unit"],
    ]


def test_the_rest_of_a_drawing_is_a_note_and_no_prose(
    tmp_path: Path, library: str
) -> None:
    found = _records(mechanical(tmp_path / "pump.pdf"), library)

    assert "prose" not in found
    [note] = found["note"]
    assert "All dimensions in mm" in note.text
    assert "Impeller" not in note.text


def _sideways(path: Path, turn: int) -> Path:
    """A sheet that is stored sideways and shown upright, as CAD exports do."""
    upright = pymupdf.open(mechanical(path.with_name("upright.pdf")))
    size = upright[0].rect
    document = pymupdf.open()
    page = document.new_page(width=size.height, height=size.width)
    page.show_pdf_page(page.rect, upright, 0, rotate=turn)
    page.set_rotation(turn)
    document.save(path)
    return path


@pytest.mark.parametrize("turn", [90, 270])
def test_a_rotated_sheet_is_read_as_it_is_shown(
    tmp_path: Path, library: str, turn: int
) -> None:
    found = _records(_sideways(tmp_path / "pump.pdf", turn), library)

    assert found["title_block"][0].data["fields"]["revision"]["value"] == "B"
    assert sorted(found["parts_list"][0].data["rows"])[0][:2] == ["1", "Impeller IW-3"]


def test_room_labels_give_the_rooms_of_a_storey(tmp_path: Path, library: str) -> None:
    found = _records(floor_plan(tmp_path / "plan.pdf"), library)

    [rooms] = found["room_label"]
    assert rooms.data["header"] == ["Room", "Name", "Area [m2]", "Storey", "Building"]
    assert rooms.data["rows"] == [
        ["R-012", "Machine room", "48", "Basement", "B"],
        ["R-105", "Control room", "20,5", "Basement", "B"],
    ]
    assert "3000" in found["note"][0].text


def test_a_project_can_give_its_own_room_pattern(tmp_path: Path, library: str) -> None:
    plan = floor_plan(tmp_path / "plan.pdf")
    found = _records(plan, library, room_pattern=r"R-1\d\d")

    assert [r[0] for r in found["room_label"][0].data["rows"]] == ["R-105"]


def _checked(library: str, path: Path, *others: Path) -> tuple[str, dict]:
    records = read_documents([path, *others], pdf_library=library).records
    [block] = [r for r in records if r.kind == "title_block"]
    return block.checked, block.data["fields"]


def test_a_value_without_a_second_source_stays_open(
    tmp_path: Path, library: str
) -> None:
    state, fields = _checked(library, mechanical(tmp_path / "pump.pdf"))

    assert state == "open"
    assert fields["drawing_number"]["state"] == "open"


def test_the_file_name_is_a_second_source(tmp_path: Path, library: str) -> None:
    state, fields = _checked(library, mechanical(tmp_path / "M-1001_rev_C.pdf"))

    assert fields["drawing_number"]["state"] == "confirmed"
    assert fields["revision"] == {
        "value": "B",
        "state": "conflict",
        "source": "file name",
        "other": "C",
    }
    assert state == "conflict"


def test_a_drawing_list_is_a_second_source(tmp_path: Path, library: str) -> None:
    listed = tmp_path / "drawing-list.csv"
    listed.write_text(
        "Drawing No;Revision;Title;Scale\nM-1001;B;Pump unit;1:5\n", encoding="utf-8"
    )

    state, fields = _checked(library, mechanical(tmp_path / "pump.pdf"), listed)

    assert state == "confirmed"
    assert fields["title"]["source"] == "drawing list"


def test_read_shows_conflicts_to_a_person(
    tmp_path: Path, library: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    mechanical(tmp_path / "M-1001_rev_C.pdf", fields=TITLE_BLOCK)

    result = CliRunner().invoke(
        app, ["read", "M-1001_rev_C.pdf", "--pdf-library", library]
    )

    assert result.exit_code == 0, result.output
    assert "conflict: M-1001_rev_C, revision: title block B, file name C" in (
        result.output
    )
    assert "not confirmed by a second source: scale, title" in result.output


def test_a_wrong_room_pattern_is_reported(tmp_path: Path) -> None:
    path = floor_plan(tmp_path / "plan.pdf")

    result = CliRunner().invoke(app, ["read", str(path), "--room-pattern", "("])

    assert result.exit_code == 1
    assert "room pattern" in result.output


def _ruled(path: Path) -> Path:
    """A ruled title block that the parts list touches, labels above values."""
    document = pymupdf.open()
    page = _page(document)
    _grid(page, 560, 428, [["1", "Impeller", "1"], ["Pos", "Description", "Qty"]])

    def cell(x0: float, y0: float, x1: float, label: str, value: str) -> None:
        page.draw_rect((x0, y0, x1, y0 + 25))
        page.insert_text((x0 + 3, y0 + 8), label, fontsize=6)
        page.insert_text((x0 + 3, y0 + 21), value, fontsize=10)

    cell(560, 460, 680, "Title", "Casing")
    cell(680, 460, 760, "Scale", "1:2")
    cell(560, 485, 680, "Drawing No", "PU-4711")
    cell(680, 485, 760, "Revision", "B")
    document.save(path)
    return path


def test_a_ruled_title_block_has_labels_above_the_values(
    tmp_path: Path, library: str
) -> None:
    found = _records(_ruled(tmp_path / "casing.pdf"), library)

    fields = found["title_block"][0].data["fields"]
    assert {k: v["value"] for k, v in fields.items()} == {
        "title": "Casing",
        "scale": "1:2",
        "drawing_number": "PU-4711",
        "revision": "B",
    }
    assert found["parts_list"][0].data["rows"] == [["1", "Impeller", "1", "Casing"]]


def test_pymupdf_is_not_needed_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = mechanical(tmp_path / "pump.pdf")
    monkeypatch.setitem(sys.modules, "pymupdf", None)  # an import now fails
    monkeypatch.delitem(sys.modules, "runewright.reading.pdf_pymupdf", raising=False)

    records = read_documents([path]).records

    assert "parts_list" in {r.kind for r in records}


def test_a_list_inside_a_drawing_frame_is_found(tmp_path: Path, library: str) -> None:
    document = pymupdf.open()
    page = _page(document)
    page.draw_rect((20, 20, 788, 575))
    _grid(page, 588, 527, [["Pos", "Description", "Qty"], ["1", "Impeller", "1"]])
    page.insert_text((100, 400), "Drawing No: F-1")
    page.draw_circle((300, 300), 60)
    document.save(tmp_path / "frame.pdf")

    found = _records(tmp_path / "frame.pdf", library)

    assert found["parts_list"][0].data["rows"] == [["1", "Impeller", "1", "F-1"]]
