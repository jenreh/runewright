"""What the page shows of the documents. All rules here need no database."""

from collections import Counter
from collections.abc import Sequence
from itertools import accumulate
from typing import Final

from runewright.base import DomainModel
from runewright_ui.texts import text

from runewright_documents.backend.models import (
    UNREAD_TYPES,
    Document,
    DocumentStatus,
    DocumentType,
)

_HIGHEST_BAR: Final = 44
_LOWEST_BAR: Final = 3
_FEWEST_PLACES: Final = 14.3
"""With fewer pages the bars would be too wide."""

_MOST_BARS: Final = 100
"""With more bars they would be too thin."""

_PAGED: Final = frozenset({DocumentType.PDF, DocumentType.POWERPOINT})
"""Only these formats say where a page ends."""

_COLORS: Final = {
    DocumentType.PDF: 1,
    DocumentType.CSV: 2,
    DocumentType.HTML: 2,
    DocumentType.IMAGE: 2,
}
_OFFICE_COLOR: Final = 3


class Row(DomainModel):
    """One document in the list."""

    id: int
    name: str
    about: str
    found: str
    color: str
    state: str
    level: str = ""
    """``check`` and ``failed`` are marked, all others are plain text."""

    can_confirm: bool
    pages: int
    bars: list[int]
    """The height of each bar. 0 is no bar. In a long document a bar has several pages."""

    places: float
    """The number of bars that fit into the map."""

    width: str


def _counted(key: str, count: int) -> str:
    return text(f"documents.{key}.{'one' if count == 1 else 'many'}", count=count)


def _about(document: Document) -> str:
    """Return the type and the languages."""
    pages = len(document.page_kinds)
    is_scan = document.type == DocumentType.PDF and pages == document.empty_pages > 0
    about = text(f"documents.type.{'scan' if is_scan else document.type}")
    if document.languages:
        languages = [text(f"language.{each}") for each in document.languages]
        if len(languages) == 2:
            first, second = languages
            languages = [text("documents.and", first=first, second=second)]
        about = text("documents.about", type=about, languages=", ".join(languages))
    return about


def _size(size: int) -> str:
    kilobytes = size / 1024
    if kilobytes < 1024:
        return f"{max(1, round(kilobytes))} KB"
    return f"{kilobytes / 1024:.1f} MB"


def _found(document: Document) -> str:
    """Return the pages with their tables and figures, or with their passages."""
    if document.status != DocumentStatus.READ:
        return _size(document.size)
    letters = Counter("".join(document.page_kinds))
    is_paged = document.type in _PAGED
    parts = [_counted("pages", document.pages)] if is_paged else []
    if letters["t"]:
        parts.append(_counted("tables", letters["t"]))
    elif letters and not is_paged:
        parts.append(text("documents.tables.none"))
    if letters["f"]:
        parts.append(_counted("figures", letters["f"]))
    if not letters:
        parts.append(text("documents.nothing"))
    elif not letters["t"] and not letters["f"]:
        parts.append(_counted("passages", letters["p"]))
    line = ", ".join(parts)
    return line[:1].upper() + line[1:]


def _state(document: Document) -> tuple[str, str]:
    """Return the text for the state and how it is marked."""
    if document.status == DocumentStatus.FAILED:
        return text(f"documents.state.{document.problem}"), "failed"
    if document.is_open:
        return text(f"documents.state.{document.status}"), ""
    if empty := document.empty_pages:
        if document.type in UNREAD_TYPES:
            return text("documents.state.unread"), "check"
        if empty == len(document.page_kinds):
            return text("documents.state.no_text"), "check"
        return _counted("state.empty", empty), "check"
    is_confirmed = document.is_subject_confirmed
    return text(f"documents.state.{'' if is_confirmed else 'un'}confirmed"), ""


def _counts(document: Document) -> list[float]:
    """Return how much was found for each bar of the page map.

    A long document has more pages than bars. A bar then shows the average of its
    pages, and the pages at its edges count only with their part.
    """
    counts = [len(kinds) for kinds in document.page_kinds]
    pages = len(counts)
    if pages <= _MOST_BARS:
        return list(counts)
    before = [0, *accumulate(counts)]

    def until(bar: int) -> int:
        """Return what was found before *bar*, in whole numbers, so 0 stays 0."""
        page, part = divmod(bar * pages, _MOST_BARS)
        return before[page] * _MOST_BARS + (part * counts[page] if part else 0)

    return [(until(bar + 1) - until(bar)) / pages for bar in range(_MOST_BARS)]


def rows(documents: Sequence[Document], *, can_edit: bool) -> list[Row]:
    """Return the list. All page maps have the same scale."""
    found = [_counts(document) for document in documents]
    most = max((count for counts in found for count in counts), default=0)
    longest = max([_FEWEST_PLACES, *map(len, found)])

    def height(count: float) -> int:
        higher = _HIGHEST_BAR - _LOWEST_BAR
        return _LOWEST_BAR + round(higher * count / most) if count else 0

    def row(document: Document, counts: list[float]) -> Row:
        state, level = _state(document)
        is_plain = document.status == DocumentStatus.READ and not level
        places = max(_FEWEST_PLACES, len(counts))
        return Row(
            id=document.id,
            name=document.name,
            about=_about(document),
            found=_found(document),
            color=f"var(--rw-document-{_COLORS.get(document.type, _OFFICE_COLOR)})",
            state=state,
            level=level,
            can_confirm=can_edit and is_plain and not document.is_subject_confirmed,
            pages=len(document.page_kinds),
            bars=[height(count) for count in counts],
            places=places,
            width=f"{100 * places / longest:.4g}%",
        )

    return [row(*each) for each in zip(documents, found, strict=True)]


def summary(documents: Sequence[Document]) -> str:
    """Return the line below the title of the page."""
    if not documents:
        return text("documents.none")
    return text(
        "documents.summary",
        documents=_counted("documents", len(documents)),
        pages=_counted("pages", sum(document.pages for document in documents)),
    )
