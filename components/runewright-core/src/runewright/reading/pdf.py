"""The libraries that can tell where things stand on a PDF page."""

from pathlib import Path
from typing import Literal

from runewright.reading.drawings import Page

type PdfLibrary = Literal["pypdfium2", "pymupdf"]
PDF_LIBRARY: PdfLibrary = "pypdfium2"


def drawing_pages(path: Path, library: PdfLibrary = PDF_LIBRARY) -> list[Page]:
    """Return the pages of *path* that have enough line work to be drawings."""
    # Imported when chosen, so PyMuPDF (AGPL) is only loaded on request.
    if library == "pymupdf":
        from runewright.reading import pdf_pymupdf as adapter  # noqa: PLC0415
    else:
        from runewright.reading import pdf_pdfium as adapter  # noqa: PLC0415
    return adapter.drawing_pages(path)
