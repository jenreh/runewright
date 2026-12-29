"""The type of an uploaded file, from its content and from its name."""

import re
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePath
from typing import Final

from runewright_documents.backend.models import DocumentType

_HEAD: Final = 4096

_IMAGES: Final = {
    ".png": re.compile(rb"\x89PNG\r\n\x1a\n"),
    ".jpg": re.compile(rb"\xff\xd8\xff"),
    ".jpeg": re.compile(rb"\xff\xd8\xff"),
    ".gif": re.compile(rb"GIF8[79]a"),
    ".webp": re.compile(rb"RIFF.{4}WEBP", re.DOTALL),
}
_TAG: Final = re.compile(rb"<(!doctype html|html|head|body|div|p|table|h[1-6])\b", re.I)
# Everything below the space except tab, line feed, form feed and carriage return
_CONTROL: Final = re.compile(rb"[\x00-\x08\x0b\x0e-\x1f]")

MEDIA_TYPES: Final = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument"
    ".presentationml.presentation",
    ".csv": "text/csv",
    ".html": "text/html",
    ".htm": "text/html",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}
"""The endings that a file may have."""


def ending(name: str) -> str:
    """Return the ending of a file name in small letters."""
    return PurePath(name).suffix.lower()


def file_type(path: Path, name: str) -> DocumentType | None:
    """Return the type of the file, or nothing if *name* promises something else."""
    with path.open("rb") as file:
        head = file.read(_HEAD)
    if (found := ending(name)) in _IMAGES:
        return DocumentType.IMAGE if _IMAGES[found].match(head) else None
    type_, fits = _CHECKS.get(found, (None, None))
    return type_ if fits and fits(path, head) else None


def _is_pdf(_: Path, head: bytes) -> bool:
    return b"%PDF-" in head[:1024]


def _holds(part: str) -> Callable[[Path, bytes], bool]:
    """Return a check for an Office file, which is an archive with this *part*."""

    def check(path: Path, _: bytes) -> bool:
        try:
            with zipfile.ZipFile(path) as archive:
                return part in archive.namelist()
        except zipfile.BadZipFile:
            return False

    return check


def _is_text(_: Path, head: bytes) -> bool:
    return bool(head) and not _CONTROL.search(head) and not head.startswith(b"%PDF-")


def _is_web_page(path: Path, head: bytes) -> bool:
    return _is_text(path, head) and bool(_TAG.search(head))


_CHECKS: Final = {
    ".pdf": (DocumentType.PDF, _is_pdf),
    ".docx": (DocumentType.WORD, _holds("word/document.xml")),
    ".xlsx": (DocumentType.EXCEL, _holds("xl/workbook.xml")),
    ".pptx": (DocumentType.POWERPOINT, _holds("ppt/presentation.xml")),
    ".csv": (DocumentType.CSV, _is_text),
    ".html": (DocumentType.HTML, _is_web_page),
    ".htm": (DocumentType.HTML, _is_web_page),
}
