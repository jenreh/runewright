"""Read files and folders into evidence records."""

import re
from collections import Counter
from pathlib import Path
from typing import Literal

from runewright.evidence import Evidence
from runewright.reading.adapters import READERS, read_docling, read_pdf
from runewright.reading.cutting import CHUNK_SIZE, to_evidence
from runewright.reading.docling import SUFFIXES as DOCLING_SUFFIXES
from runewright.reading.domain import DocumentSummary, ReadingError, ReadResult
from runewright.reading.drawings import ROOM_PATTERN, check_title_blocks
from runewright.reading.hashing import file_hash
from runewright.reading.pdf import PDF_LIBRARY, PdfLibrary

_NOT_YET = "this kind of file is not read yet"
TABLES = ("table", "parts_list", "room_label")
type Parser = Literal["native", "docling"]


def _files(
    paths: list[Path], suffixes: frozenset[str]
) -> tuple[list[tuple[Path, str]], list[str]]:
    """Return the readable files with their path below the given folder."""
    found: dict[Path, tuple[Path, str]] = {}  # by the file it is, to read it once
    skipped: list[str] = []
    for path in paths:
        if path.is_file():
            if path.suffix.lower() not in suffixes:
                raise ReadingError(f"{path.name}: {_NOT_YET}")
            found[path.resolve()] = (path, path.name)
            continue
        if not path.is_dir():
            raise ReadingError(f"{path} does not exist")
        for file in sorted(path.rglob("*")):
            name = file.relative_to(path)
            hidden = any(p.startswith((".", "~$")) for p in name.parts)
            if hidden or not file.is_file():
                continue
            if file.suffix.lower() in suffixes:
                found[file.resolve()] = (file, name.as_posix())
            else:
                skipped.append(f"{name.as_posix()}: {_NOT_YET}")
    return list(found.values()), skipped


def _ids(files: list[tuple[Path, str]]) -> list[str]:
    """Name each document after its file, with more of the path if names repeat."""
    stems = Counter(path.stem for path, _ in files)
    names = Counter(path.name for path, _ in files)
    ids = [
        path.stem
        if stems[path.stem] == 1
        else (path.name if names[path.name] == 1 else below)
        for path, below in files
    ]
    # Two inputs can hold the same path below them: add folders until all differ.
    parts = [path.resolve().parts for path, _ in files]
    depth = 1
    while repeated := {i for i, count in Counter(ids).items() if count > 1}:
        depth += 1
        ids = [
            "/".join(p[-depth:]) if i in repeated else i
            for i, p in zip(ids, parts, strict=True)
        ]
    return ids


def _compare_columns(records: list[Evidence]) -> list[Evidence]:
    """Note for each column which columns of other tables hold its values."""
    values: dict[tuple[str, int], tuple[str, set[str]]] = {}
    for record in records:
        if record.kind not in TABLES:
            continue
        for i, column in enumerate(record.data["columns"]):
            cells = {r[i] for r in record.data["rows"] if r[i]}
            if column["type"] == "text" and len(cells) >= 3:
                title = f"{record.document_id}: {column['name']}"
                values[(record.id, i)] = (title, cells)
    for record in records:
        if record.kind not in TABLES:
            continue
        for i, column in enumerate(record.data["columns"]):
            if (record.id, i) not in values:
                continue
            mine = values[(record.id, i)][1]
            column["same_values"] = [
                title
                for (other, _), (title, cells) in values.items()
                if other != record.id and len(mine & cells) >= 0.8 * len(mine)
            ]
    return records


def read_documents(
    paths: list[Path],
    *,
    chunk_size: int = CHUNK_SIZE,
    room_pattern: str = ROOM_PATTERN,
    pdf_library: PdfLibrary = PDF_LIBRARY,
    parser: Parser = "native",
    cache: Path | None = None,
) -> ReadResult:
    """Read every file of *paths*. A damaged file does not stop the others.

    *cache* is the folder that keeps what docling converted, for the next run.
    """
    try:
        re.compile(room_pattern)
    except re.error as exc:
        raise ReadingError(f"the room pattern is not valid: {exc}") from exc
    suffixes = frozenset(READERS)
    if parser == "docling":
        suffixes |= DOCLING_SUFFIXES
    files, warnings = _files(paths, suffixes)
    records: list[Evidence] = []
    documents: list[DocumentSummary] = []
    errors: list[str] = []
    names: dict[str, str] = {}
    for (path, below), document_id in zip(files, _ids(files), strict=True):
        try:
            suffix = path.suffix.lower()
            source_hash = file_hash(path)
            if parser == "docling" and suffix in DOCLING_SUFFIXES:
                blocks, notes = read_docling(path, room_pattern, pdf_library, cache)
            elif suffix == ".pdf":
                blocks, notes = read_pdf(path, room_pattern, pdf_library)
            else:
                blocks, notes = READERS[suffix](path)
            found = to_evidence(
                document_id,
                blocks,
                chunk_size=chunk_size,
                file=path.name,
                source_hash=source_hash,
            )
        except Exception as exc:  # noqa: BLE001 - a hostile file can raise anything
            errors.append(f"{below}: cannot be read: {type(exc).__name__}: {exc}")
            continue
        warnings += [f"{below}: {note}" for note in notes]
        records += found
        names[document_id] = path.stem
        documents.append(
            DocumentSummary(
                document_id=document_id,
                passages=sum(r.kind == "prose" for r in found),
                tables=sum(r.kind in TABLES for r in found),
            )
        )
    records, review = check_title_blocks(_compare_columns(records), names)
    return ReadResult(
        records=records,
        review=review,
        documents=documents,
        warnings=warnings,
        errors=errors,
    )
