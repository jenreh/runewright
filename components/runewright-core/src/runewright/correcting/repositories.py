"""Read and extend ``corrections.jsonl``."""

from pathlib import Path

from pydantic import ValidationError

from runewright.correcting.domain import Correction, CorrectionError

FILE = "corrections.jsonl"


def load_log(path: Path) -> list[Correction]:
    """Return all entries of the file at *path*, or none if there is no file."""
    if not path.exists():
        return []
    try:
        # Not splitlines(), because a quote can hold other line separators.
        lines = path.read_text(encoding="utf-8").split("\n")
    except (OSError, UnicodeError) as exc:
        raise CorrectionError(f"{path} cannot be read: {exc}") from exc
    entries = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            entries.append(Correction.model_validate_json(line))
        except ValidationError as exc:
            problems = "; ".join(
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()
            )
            raise CorrectionError(f"{path}, line {number}: {problems}") from exc
    return entries


def append_entry(path: Path, entry: Correction) -> None:
    """Add *entry* at the end. Earlier lines are never written again."""
    try:
        with path.open("a", encoding="utf-8") as file:
            file.write(entry.line() + "\n")
    except OSError as exc:
        raise CorrectionError(f"{path} cannot be written: {exc}") from exc
