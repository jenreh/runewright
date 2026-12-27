"""Where the words, tables and lines of a PDF page are, read with PyMuPDF."""

from pathlib import Path

import pymupdf

from runewright.reading.drawings import MAX_WORDS, MIN_PATHS, Grid, Page, Segment


def _segments(words: list[tuple]) -> list[Segment]:
    """Join the words of a line unless a wide gap divides them."""
    found: list[list] = []
    for x0, y0, x1, y1, text, *line in sorted(words, key=lambda w: w[5:]):
        last = found[-1] if found else None
        if last and last[5] == line[:2] and x0 - last[3] < (y1 - y0):
            last[0] += f" {text}"
            last[3], last[4] = max(last[3], x1), max(last[4], y1)
        else:
            found.append([text, x0, y0, x1, y1, line[:2]])
    return [Segment(text=t, x0=a, y0=b, x1=c, y1=d) for t, a, b, c, d, _ in found]


def drawing_pages(path: Path) -> list[Page]:
    """Return the pages of *path* that have enough line work to be drawings."""
    pages = []
    with pymupdf.open(path) as document:
        for number, page in enumerate(document, 1):
            if page.rotation:
                page.remove_rotation()  # the content turns, what is shown stays
            paths = len(page.get_drawings())
            words = page.get_text("words")
            if paths < MIN_PATHS or len(words) > MAX_WORDS:
                continue
            # The layout plugin finds no tables on a drawing, so it is off.
            tables = page.find_tables(use_layout=False).tables
            grids = [
                Grid(
                    rows=[
                        [" ".join((c or "").split()) for c in r] for r in t.extract()
                    ],
                    boxes=[tuple(r.bbox) for r in t.rows],
                )
                for t in tables
            ]
            pages.append(
                Page(
                    number=number,
                    segments=_segments(words),
                    grids=grids,
                    paths=paths,
                    words=len(words),
                )
            )
    return pages
