"""The type of a file follows from its content, and its name must agree."""

from pathlib import Path

import pytest
from runewright_documents.backend.filetype import file_type
from runewright_documents.backend.models import DocumentType

from tests.support.documents import one_of_each, pdf


@pytest.mark.parametrize("type_", list(DocumentType))
def test_every_type_is_recognized(type_: DocumentType, tmp_path: Path) -> None:
    path = one_of_each(tmp_path)[type_]

    assert file_type(path, path.name) == type_
    assert file_type(path, path.name.upper()) == type_


@pytest.mark.parametrize("ending", [".pdf", ".docx", ".csv", ".html", ".png", ".exe"])
def test_a_program_is_no_document(ending: str, tmp_path: Path) -> None:
    program = tmp_path / "file"
    program.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00 this is a program")

    assert file_type(program, f"manual{ending}") is None


@pytest.mark.parametrize("name", ["manual.docx", "manual.html", "manual.csv", "manual"])
def test_the_ending_must_fit_the_content(name: str, tmp_path: Path) -> None:
    assert file_type(pdf(tmp_path / "file"), name) is None


def test_an_office_file_is_not_another_office_file(tmp_path: Path) -> None:
    files = one_of_each(tmp_path)

    assert file_type(files["word"], "report.xlsx") is None
    assert file_type(files["excel"], "list.pptx") is None


def test_a_damaged_archive_is_no_document(tmp_path: Path) -> None:
    broken = tmp_path / "file"
    broken.write_bytes(b"PK\x03\x04 and nothing else")

    assert file_type(broken, "report.docx") is None


def test_a_text_without_a_tag_is_no_web_page(tmp_path: Path) -> None:
    text = tmp_path / "file"
    text.write_text("Part;Mass")

    assert file_type(text, "page.html") is None


def test_a_table_from_excel_on_windows_is_recognized(tmp_path: Path) -> None:
    table = tmp_path / "file"
    table.write_bytes("Behälter;Größe\nTank;5\n".encode("cp1252"))

    assert file_type(table, "table.csv") == DocumentType.CSV
