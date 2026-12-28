"""Files are read in a process of their own."""

import os
from pathlib import Path

import pytest
from runewright_documents.backend import reader
from runewright_documents.backend.models import ReadingProblem
from runewright_documents.backend.reader import ReadingFailedError, read_file

from tests.support.documents import PUMP, PUMPE, one_of_each, pdf


async def test_a_pdf_is_read_page_by_page(tmp_path: Path) -> None:
    found = await read_file(pdf(tmp_path / "manual.pdf", PUMP, "", PUMPE))

    assert found.pages == 3
    assert [record["page"] for record in found.records] == [1, 3]
    assert "P-101" in found.records[0]["text"]


async def test_a_page_that_the_format_does_not_name_is_the_first(
    tmp_path: Path,
) -> None:
    found = await read_file(one_of_each(tmp_path)["word"])

    assert found.pages == 1
    assert {record["page"] for record in found.records} == {None}
    assert {record["kind"] for record in found.records} == {"prose", "table"}


async def test_the_slides_are_counted_but_not_read(tmp_path: Path) -> None:
    found = await read_file(one_of_each(tmp_path)["powerpoint"])

    assert (found.pages, found.records) == (2, [])


async def test_a_picture_is_one_page_without_text(tmp_path: Path) -> None:
    found = await read_file(one_of_each(tmp_path)["image"])

    assert (found.pages, found.records) == (1, [])


async def test_a_damaged_file_says_so(tmp_path: Path) -> None:
    broken = tmp_path / "manual.pdf"
    broken.write_bytes(b"%PDF-1.7 and nothing else")

    with pytest.raises(ReadingFailedError) as error:
        await read_file(broken)

    assert error.value.problem == ReadingProblem.DAMAGED


async def test_a_file_that_takes_too_long_is_given_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = tmp_path / "slow.py"
    program.write_text(
        "import os, pathlib, time\n"
        f"pathlib.Path({str(tmp_path / 'pid')!r}).write_text(str(os.getpid()))\n"
        "time.sleep(60)\n"
    )
    monkeypatch.setattr(reader, "_PROGRAM", program)

    with pytest.raises(ReadingFailedError) as error:
        await read_file(tmp_path / "manual.pdf", seconds=1)

    assert error.value.problem == ReadingProblem.TOO_SLOW
    with pytest.raises(ProcessLookupError):
        os.kill(int((tmp_path / "pid").read_text()), 0)


async def test_the_program_gets_no_settings_of_the_app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file can be made to attack the program that reads it."""
    program = tmp_path / "show.py"
    program.write_text(
        "import json, os, sys\n"
        "secret = 'RW_TEST_PASSWORD' in os.environ\n"
        "print(json.dumps({'pages': 7 if secret else 1, 'records': []}))\n"
    )
    monkeypatch.setattr(reader, "_PROGRAM", program)
    monkeypatch.setenv("RW_TEST_PASSWORD", "invented")

    assert (await read_file(tmp_path / "manual.pdf")).pages == 1


def test_the_program_does_not_load_the_app() -> None:
    """``appkit_commons`` reads the file with the passwords when it is imported."""
    source = reader._PROGRAM.read_text()  # noqa: SLF001

    assert "appkit" not in source
    assert "runewright_" not in source
