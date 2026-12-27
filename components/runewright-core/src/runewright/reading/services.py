"""Read files and folders into evidence records."""

from collections import Counter
from pathlib import Path

from runewright.evidence import Evidence
from runewright.reading.adapters import READERS
from runewright.reading.cutting import CHUNK_SIZE, to_evidence
from runewright.reading.domain import DocumentSummary, ReadingError, ReadResult

_NOT_YET = "this kind of file is not read yet"


def _files(paths: list[Path]) -> tuple[list[tuple[Path, str]], list[str]]:
    """Return the readable files with their path below the given folder."""
    found: dict[Path, str] = {}
    skipped: list[str] = []
    for path in paths:
        if path.is_file():
            if path.suffix.lower() not in READERS:
                raise ReadingError(f"{path.name}: {_NOT_YET}")
            found[path] = path.name
            continue
        if not path.is_dir():
            raise ReadingError(f"{path} does not exist")
        for file in sorted(path.rglob("*")):
            name = file.relative_to(path)
            hidden = any(p.startswith((".", "~$")) for p in name.parts)
            if hidden or not file.is_file():
                continue
            if file.suffix.lower() in READERS:
                found[file] = name.as_posix()
            else:
                skipped.append(f"{name.as_posix()}: {_NOT_YET}")
    return list(found.items()), skipped


def _ids(files: list[tuple[Path, str]]) -> list[str]:
    """Name each document after its file, with more of the path if names repeat."""
    stems = Counter(path.stem for path, _ in files)
    names = Counter(path.name for path, _ in files)
    return [
        path.stem
        if stems[path.stem] == 1
        else (path.name if names[path.name] == 1 else below)
        for path, below in files
    ]


def _compare_columns(records: list[Evidence]) -> list[Evidence]:
    """Note for each column which columns of other tables hold its values."""
    values: dict[tuple[str, int], tuple[str, set[str]]] = {}
    for record in records:
        if record.kind != "table":
            continue
        for i, column in enumerate(record.data["columns"]):
            cells = {r[i] for r in record.data["rows"] if r[i]}
            if column["type"] == "text" and len(cells) >= 3:
                title = f"{record.document_id}: {column['name']}"
                values[(record.id, i)] = (title, cells)
    for record in records:
        if record.kind != "table":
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


def read_documents(paths: list[Path], *, chunk_size: int = CHUNK_SIZE) -> ReadResult:
    """Read every file of *paths*. A damaged file does not stop the others."""
    files, warnings = _files(paths)
    records: list[Evidence] = []
    documents: list[DocumentSummary] = []
    errors: list[str] = []
    for (path, below), document_id in zip(files, _ids(files), strict=True):
        try:
            blocks, notes = READERS[path.suffix.lower()](path)
            found = to_evidence(
                document_id, blocks, chunk_size=chunk_size, file=path.name
            )
        except Exception as exc:  # noqa: BLE001 - a hostile file can raise anything
            errors.append(f"{below}: cannot be read: {type(exc).__name__}: {exc}")
            continue
        warnings += [f"{below}: {note}" for note in notes]
        records += found
        documents.append(
            DocumentSummary(
                document_id=document_id,
                passages=sum(r.kind == "prose" for r in found),
                tables=sum(r.kind == "table" for r in found),
            )
        )
    return ReadResult(
        records=_compare_columns(records),
        documents=documents,
        warnings=warnings,
        errors=errors,
    )
