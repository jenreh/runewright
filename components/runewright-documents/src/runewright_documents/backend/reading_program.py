"""Read one file and print what is in it as JSON.

This runs as a program of its own, see ``reader.py``. It imports only the core,
because the packages of the app load the settings with the passwords.
"""

import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import pypdfium2
from runewright.reading import read_documents

_UNREAD = {".pptx", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


def _count_pages(path: Path) -> int:
    if path.suffix == ".pdf":
        with pypdfium2.PdfDocument(path) as document:
            return len(document)
    if path.suffix == ".pptx":
        with zipfile.ZipFile(path) as archive:
            slides = (
                re.fullmatch(r"ppt/slides/slide\d+\.xml", n) for n in archive.namelist()
            )
            return max(1, sum(map(bool, slides)))
    return 1


def read(path: Path) -> dict[str, Any]:
    """Return the number of pages and the records of a file."""
    records = []
    if path.suffix not in _UNREAD:
        result = read_documents([path])
        if result.errors:
            raise ValueError("the file is damaged")
        records = [record.model_dump(mode="json") for record in result.records]
    return {"pages": _count_pages(path), "records": records}


if __name__ == "__main__":
    json.dump(read(Path(sys.argv[1])), sys.stdout)
