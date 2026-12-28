import hashlib
import zipfile
from pathlib import Path

import docx
import openpyxl
import pytest
from runewright.reading import ReadingError, read_documents


def _pdf(path: Path, pages: list[list[str]]) -> Path:
    """Write a small PDF with the given lines on each page."""
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for i, lines in enumerate(pages):
        text = "".join(f"({line}) Tj 0 -20 Td " for line in lines)
        stream = f"BT /F1 12 Tf 50 750 Td {text}ET"
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>"
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    return _write_objects(path, objects)


def _write_objects(path: Path, objects: list[str]) -> Path:
    """Write a PDF of the given objects, the first one is the catalog."""
    body, offsets = "%PDF-1.4\n", []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n{content}\nendobj\n"
    start = len(body)
    body += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    body += "".join(f"{o:010} 00000 n \n" for o in offsets)
    body += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
    path.write_bytes((body + f"startxref\n{start}\n%%EOF").encode("latin-1"))
    return path


def _read(path: Path, **options):
    return read_documents([path], **options)


def _texts(result):
    return [(r.kind, r.section, r.text) for r in result.records]


def test_markdown(tmp_path) -> None:
    path = tmp_path / "manual.md"
    path.write_text(
        "# Pumps\n\nPump P-1 runs.\n\n| Tag | Room |\n|---|---|\n| P-1 | R-2 |\n",
        encoding="utf-8",
    )

    result = _read(path)

    assert _texts(result) == [
        ("prose", "Pumps", "Pump P-1 runs."),
        ("table", "Pumps", "Tag | Room\nP-1 | R-2"),
    ]
    assert result.records[0].document_id == "manual"


def test_html(tmp_path) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        "<html><head><style>p{}</style><script>alert(1)</script></head><body>"
        "<h1>Pumps</h1><p>Pump <b>P-1</b> runs.</p>"
        "<table><tr><th>Tag</th><th colspan=2>Room</th></tr>"
        "<tr><td rowspan=2>P-1</td><td>R</td><td>2</td></tr>"
        "<tr><td>S</td><td>3</td></tr></table></body></html>",
        encoding="utf-8",
    )

    prose, table = _read(path).records

    assert (prose.section, prose.text) == ("Pumps", "Pump P-1 runs.")
    assert table.data["header"] == ["Tag", "Room", "Room"]
    assert table.data["rows"] == [["P-1", "R", "2"], ["P-1", "S", "3"]]


def test_word(tmp_path) -> None:
    path = tmp_path / "policy.docx"
    document = docx.Document()
    document.add_heading("Travel", level=1)
    document.add_paragraph("A trip needs approval.")
    table = document.add_table(rows=3, cols=2)
    for row, values in enumerate([["Grade", "Class"], ["A", "Second"], ["B", ""]]):
        for column, value in enumerate(values):
            table.cell(row, column).text = value
    table.cell(1, 1).merge(table.cell(2, 1))
    document.save(path)

    prose, found = _read(path).records

    assert (prose.section, prose.text) == ("Travel", "A trip needs approval.")
    assert found.data["rows"] == [["A", "Second"], ["B", "Second"]]


def test_excel_reads_each_sheet_and_fills_merged_cells(tmp_path) -> None:
    path = tmp_path / "pumps.xlsx"
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Pumps"
    for row in [["Tag", "Hall", "Bar"], ["P-1", "H1", 16.0], ["P-2", None, 10.5]]:
        sheet.append(row)
    sheet.merge_cells("B2:B3")
    book.create_sheet("Empty")
    book.save(path)

    (record,) = _read(path).records

    assert record.section == "Pumps"
    assert record.data["rows"] == [["P-1", "H1", "16"], ["P-2", "H1", "10.5"]]


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1252"])
def test_csv(tmp_path, encoding) -> None:
    path = tmp_path / "pumps.csv"
    path.write_text("Tag;Länge\nP-1;1,5\nP-2;2\n", encoding=encoding)

    (record,) = _read(path).records

    assert record.data["header"] == ["Tag", "Länge"]
    assert record.data["rows"] == [["P-1", "1,5"], ["P-2", "2"]]


def test_pdf_text_with_pages_and_repeated_headers(tmp_path) -> None:
    pages = [
        ["ACME Manual", f"This is the text of chapter {i}.", f"Page {i}"]
        for i in range(1, 4)
    ]
    path = _pdf(tmp_path / "manual.pdf", pages)

    result = _read(path, chunk_size=200)

    prose = [r for r in result.records if r.kind == "prose"]
    notes = [r.text for r in result.records if r.kind == "note"]
    assert "chapter 1" in prose[0].text
    assert not any("ACME" in r.text or "Page 1" in r.text for r in prose)
    assert notes == ["ACME Manual\nPage 1"]
    assert any("tables without lines are read as prose" in w for w in result.warnings)


def test_pdf_warns_about_a_page_without_text(tmp_path) -> None:
    path = _pdf(tmp_path / "scan.pdf", [["Text here."], []])

    assert any("page 2 has no text" in w for w in _read(path).warnings)


def test_continued_tables_are_joined_and_columns_compared(tmp_path) -> None:
    (tmp_path / "a.csv").write_text("Pump,Room\nP-1,R-1\nP-2,R-2\nP-3,R-3\n")
    (tmp_path / "b.csv").write_text("Place,Area\nR-1,10\nR-2,20\nR-3,30\n")

    pumps, rooms = read_documents([tmp_path]).records

    assert pumps.data["columns"][1]["same_values"] == ["b: Place"]
    assert rooms.data["columns"][0]["same_values"] == ["a: Room"]


def test_a_folder_skips_files_that_cannot_be_read(tmp_path) -> None:
    (tmp_path / "a.txt").write_text("Text.")
    (tmp_path / "slides.pptx").write_bytes(b"x")
    (tmp_path / ".hidden.txt").write_text("secret")
    (tmp_path / "~$policy.docx").write_bytes(b"lock")

    result = read_documents([tmp_path])

    assert [r.text for r in result.records] == ["Text."]
    assert result.warnings == ["slides.pptx: this kind of file is not read yet"]


def test_two_files_with_the_same_name_get_different_documents(tmp_path) -> None:
    (tmp_path / "a.txt").write_text("One.")
    (tmp_path / "a.md").write_text("Two.")

    records = read_documents([tmp_path]).records

    assert sorted(r.document_id for r in records) == ["a.md", "a.txt"]


@pytest.mark.parametrize("folders", [False, True], ids=["files", "folders"])
def test_the_same_path_below_two_inputs_gives_two_documents(tmp_path, folders) -> None:
    paths = []
    for name in ("one", "two"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "manual.txt").write_text("Text.")
        paths.append(tmp_path / name if folders else tmp_path / name / "manual.txt")

    records = read_documents(paths).records

    assert [r.document_id for r in records] == ["one/manual.txt", "two/manual.txt"]
    assert len({r.id for r in records}) == 2


def test_a_file_that_is_given_twice_is_read_once(tmp_path, monkeypatch) -> None:
    (tmp_path / "a.txt").write_text("Text.")
    monkeypatch.chdir(tmp_path)

    records = read_documents([Path("a.txt"), tmp_path / "a.txt"]).records

    assert [r.document_id for r in records] == ["a"]


@pytest.mark.parametrize(
    ("name", "content"),
    [("a.pdf", b"nonsense"), ("a.docx", b"nonsense"), ("a.xlsx", b"nonsense")],
)
def test_a_damaged_file_is_reported_and_the_others_are_read(
    tmp_path, name, content
) -> None:
    (tmp_path / name).write_bytes(content)
    (tmp_path / "b.txt").write_text("Text.")

    result = read_documents([tmp_path])

    assert len(result.records) == 1
    assert [e.startswith(f"{name}:") for e in result.errors] == [True]


def test_a_file_that_unpacks_to_too_much_is_refused(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("runewright.reading.adapters.MAX_UNPACKED", 1000)
    with zipfile.ZipFile(tmp_path / "bomb.docx", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", "0" * 2000)

    result = read_documents([tmp_path])

    assert "unpacks to more than" in result.errors[0]


def test_a_missing_path_or_a_wrong_kind_of_file_is_an_error(tmp_path) -> None:
    (tmp_path / "a.png").write_bytes(b"x")

    with pytest.raises(ReadingError, match="does not exist"):
        read_documents([tmp_path / "none"])
    with pytest.raises(ReadingError, match="not read yet"):
        read_documents([tmp_path / "a.png"])


def test_pdf_with_a_colour_gradient(tmp_path) -> None:
    """pdfium gives no matrix for a shading, as brochures and manuals use them."""
    shade = (
        "<< /ShadingType 2 /ColorSpace /DeviceGray /Coords [0 0 600 0] "
        "/Function << /FunctionType 2 /Domain [0 1] /C0 [0] /C1 [1] /N 1 >> >>"
    )
    stream = "BT /F1 12 Tf 50 750 Td (Pump P-1 runs.) Tj ET /S sh"
    path = tmp_path / "shaded.pdf"
    _write_objects(
        path,
        [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> /Shading << /S 6 0 R >> >> >>",
            f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            shade,
        ],
    )

    result = _read(path)

    assert result.errors == []
    assert [r.text for r in result.records] == ["Pump P-1 runs."]


def test_each_record_holds_the_hash_of_its_file(tmp_path) -> None:
    (tmp_path / "a.md").write_text("# A\n\nPump P-1 runs.\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("Valve V-2 is open.\n", encoding="utf-8")

    result = read_documents([tmp_path])

    hashes = {r.document_id: r.source_hash for r in result.records}
    assert hashes == {
        name: hashlib.sha256((tmp_path / f"{name}.md").read_bytes()).hexdigest()
        for name in ("a", "b")
    }


def test_a_changed_file_changes_the_hash_and_keeps_the_ids(tmp_path) -> None:
    source = tmp_path / "a.md"
    source.write_text("Pump P-1 runs.\n", encoding="utf-8")
    before = read_documents([source]).records
    source.write_text("Pump P-1 runs.\n\n", encoding="utf-8")

    after = read_documents([source]).records

    assert [r.id for r in after] == [r.id for r in before]
    assert after[0].source_hash != before[0].source_hash
