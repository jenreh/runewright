"""Read evidence files, which hold one record per line."""

from pathlib import Path

from pydantic import ValidationError

from runewright.evidence.domain import Evidence


class EvidenceError(Exception):
    """An evidence file cannot be read or has a wrong record."""


def load_evidence(path: Path) -> dict[str, Evidence]:
    """Return the records of *path* by their id."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise EvidenceError(f"{path} cannot be read: {exc}") from exc
    records: dict[str, Evidence] = {}
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = Evidence.model_validate_json(line)
        except ValidationError as exc:
            problem = exc.errors()[0]
            where = ".".join(map(str, problem["loc"])) or "record"
            raise EvidenceError(
                f"{path}, line {number}: {where}: {problem['msg']}"
            ) from exc
        if record.id in records:
            raise EvidenceError(f"{path}, line {number}: id {record.id} is there twice")
        records[record.id] = record
    return records


def save_evidence(records: list[Evidence], path: Path) -> None:
    """Write *records*, one per line."""
    lines = [r.model_dump_json() + "\n" for r in records]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(lines), encoding="utf-8")
    except OSError as exc:
        raise EvidenceError(f"{path} cannot be written: {exc}") from exc
