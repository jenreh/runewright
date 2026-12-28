"""What the page shows of each document."""

import pytest
from runewright_documents.backend.models import (
    Document,
    DocumentStatus,
    DocumentType,
    ReadingProblem,
)
from runewright_documents.backend.overview import rows, summary


def _document(**values: object) -> Document:
    return Document.model_validate(
        {
            "id": 1,
            "name": "manual.pdf",
            "type": "pdf",
            "size": 2_516_582,
            "status": "read",
            "pages": 4,
            "languages": ["de"],
            "page_kinds": ["p", "tp", "ttpp", "p"],
            **values,
        }
    )


def test_a_row_says_what_was_found() -> None:
    (row,) = rows([_document()], can_edit=True)

    assert row.about == "PDF in German"
    assert row.found == "4 pages, 3 tables"


@pytest.mark.parametrize(
    ("values", "about", "found"),
    [
        ({"languages": ["de", "en"]}, "PDF in German and English", None),
        ({"languages": []}, "PDF", None),
        ({"pages": 1, "page_kinds": ["p"]}, None, "1 page, 1 passage"),
        ({"page_kinds": ["p"] * 4}, None, "4 pages, 4 passages"),
        (
            {"type": "word", "pages": 1, "page_kinds": ["pp"]},
            None,
            "No table found, 2 passages",
        ),
        ({"page_kinds": ["tpf"] * 1, "pages": 1}, None, "1 page, 1 table, 1 figure"),
        (
            {"page_kinds": [""] * 4, "languages": []},
            "Scanned PDF",
            "4 pages, nothing found",
        ),
        ({"type": "word", "pages": 1}, "Word in German", "3 tables"),
        ({"type": "word", "pages": 1, "page_kinds": [""]}, None, "Nothing found"),
        (
            {"type": "powerpoint", "languages": [], "page_kinds": [""] * 4},
            "PowerPoint",
            "4 pages, nothing found",
        ),
        ({"status": "waiting", "page_kinds": [], "languages": []}, "PDF", "2.4 MB"),
        ({"status": "reading", "page_kinds": [], "size": 900}, None, "1 KB"),
    ],
)
def test_the_two_lines_of_a_row(
    values: dict[str, object], about: str | None, found: str | None
) -> None:
    (row,) = rows([_document(**values)], can_edit=True)

    assert about is None or row.about == about
    assert found is None or row.found == found


@pytest.mark.parametrize(
    ("values", "state", "level"),
    [
        ({"status": DocumentStatus.WAITING}, "Waiting to be read", ""),
        ({"status": DocumentStatus.READING}, "Is being read", ""),
        (
            {"status": DocumentStatus.FAILED, "problem": ReadingProblem.DAMAGED},
            "The file is damaged",
            "failed",
        ),
        (
            {"status": DocumentStatus.FAILED, "problem": ReadingProblem.TOO_SLOW},
            "Reading took too long",
            "failed",
        ),
        (
            {"page_kinds": ["p", "", "p", "p"]},
            "Check 1 empty page",
            "check",
        ),
        (
            {"page_kinds": ["p", "", "", "p"]},
            "Check 2 empty pages",
            "check",
        ),
        ({"page_kinds": [""] * 4}, "No text, please check", "check"),
        ({"page_kinds": ["f"] * 4}, "No text, please check", "check"),
        ({"page_kinds": ["p", "ff", "pf", "p"]}, "Check 1 empty page", "check"),
        (
            {"type": DocumentType.POWERPOINT, "page_kinds": [""] * 4},
            "Not read, please check",
            "check",
        ),
        ({"is_subject_confirmed": True}, "Subject confirmed", ""),
        ({}, "Subject not confirmed", ""),
    ],
)
def test_the_state_of_a_document(
    values: dict[str, object], state: str, level: str
) -> None:
    (row,) = rows([_document(**values)], can_edit=False)

    assert (row.state, row.level) == (state, level)


def test_only_editors_are_asked_for_the_subject() -> None:
    open_, confirmed = _document(), _document(is_subject_confirmed=True)

    assert [row.can_confirm for row in rows([open_, confirmed], can_edit=True)] == [
        True,
        False,
    ]
    assert not rows([open_], can_edit=False)[0].can_confirm


def test_the_bars_show_where_more_was_found() -> None:
    """The highest bar of all documents has 44 of the 48 points."""
    small, large = rows(
        [
            _document(page_kinds=["", "p"], pages=2),
            _document(page_kinds=["pppp", "pp", ""], pages=3),
        ],
        can_edit=True,
    )

    assert large.bars == [44, 23, 0]
    assert small.bars == [0, 13]


@pytest.mark.parametrize(
    ("kinds", "bars"),
    [
        (["p"] * 100, [44] * 100),
        (["pp"] * 200 + [""] * 200, [44] * 50 + [0] * 50),
        (["pppp", "", "", ""] * 100, [44] * 100),
        # The last bar has half of page 149 and all of page 150.
        (["p"] * 149 + ["ppp"], [21] * 99 + [44]),
    ],
    ids=["every page", "half is empty", "the average", "parts of pages"],
)
def test_a_long_document_has_100_bars(kinds: list[str], bars: list[int]) -> None:
    (row,) = rows([_document(pages=len(kinds), page_kinds=kinds)], can_edit=True)

    assert (row.bars, row.pages) == (bars, len(kinds))


def test_a_single_page_with_little_text_stays_visible() -> None:
    kinds = [""] * 400
    kinds[0], kinds[201] = "p" * 80, "p"

    (row,) = rows([_document(pages=400, page_kinds=kinds)], can_edit=True)

    assert {n: bar for n, bar in enumerate(row.bars) if bar} == {0: 44, 50: 4}


def test_all_bars_have_the_same_width() -> None:
    documents = [
        _document(pages=pages, page_kinds=["p"] * pages) for pages in (400, 100, 25)
    ]

    found = rows(documents, can_edit=True)

    assert [(row.width, row.places) for row in found] == [
        ("100%", 100),
        ("100%", 100),
        ("25%", 25),
    ]


def test_a_short_document_keeps_narrow_bars() -> None:
    """Its map is as wide as for 14 pages, so a click beside the bars does nothing."""
    (row,) = rows([_document(pages=2, page_kinds=["p", "p"])], can_edit=True)

    assert (row.width, row.places) == ("100%", 14.3)


def test_the_summary_counts_documents_and_pages() -> None:
    assert summary([_document(), _document()]) == (
        "2 documents, 8 pages. Taller bars mark the pages where more was found."
    )
    assert summary([_document(pages=1)]).startswith("1 document, 1 page.")
    assert summary([]) == "Add the documents that the project is about."
