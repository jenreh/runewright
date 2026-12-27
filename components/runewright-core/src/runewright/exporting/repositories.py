"""Write release folders and copy them for runic."""

import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from runewright.exporting.domain import Release, ReleaseError

MANIFEST = "release.yaml"
EXPORTED = ("ontology.yaml", "tables.yaml", "corrections.jsonl")


def load_releases(folder: Path) -> list[Release]:
    """Return the releases below *folder*, the oldest one first."""
    found = []
    for path in folder.glob(f"*/{MANIFEST}"):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            found.append(Release.model_validate(data))
        except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
            raise ReleaseError(f"{path} cannot be read: {exc}") from exc
    return sorted(found, key=lambda r: r.number)


def write_release(
    folder: Path,
    release: Release,
    *,
    ontology: str,
    tables: list[dict[str, Any]],
    log: Path,
    check: Callable[[Path], None],
) -> Path:
    """Write the folder of *release*. It appears only if *check* accepts it."""
    target = folder / release.version
    if target.exists():
        raise ReleaseError(f"the version {release.version} exists already")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temporary:
            draft = Path(temporary) / "release"
            draft.mkdir()
            (draft / "ontology.yaml").write_text(ontology, encoding="utf-8")
            if tables:
                text = yaml.safe_dump(
                    {"tables": tables}, allow_unicode=True, sort_keys=False
                )
                (draft / "tables.yaml").write_text(text, encoding="utf-8")
            if log.exists():
                shutil.copyfile(log, draft / "corrections.jsonl")
            note = yaml.safe_dump(release.model_dump(), sort_keys=False)
            (draft / MANIFEST).write_text(note, encoding="utf-8")
            check(draft)
            draft.rename(target)
    except OSError as exc:
        raise ReleaseError(f"{target} cannot be written: {exc}") from exc
    return target


def copy_release(source: Path, out: Path, *, force: bool) -> list[str]:
    """Copy the files that runic reads from *source* to *out*."""
    present = [name for name in EXPORTED if (out / name).exists()]
    if present and not force:
        raise ReleaseError(f"{out} holds {', '.join(present)}, replace with --force")
    copied = []
    try:
        out.mkdir(parents=True, exist_ok=True)
        for name in EXPORTED:
            if (source / name).exists():
                shutil.copyfile(source / name, out / name)
                copied.append(name)
            else:
                # A file of an older export would not belong to this release.
                (out / name).unlink(missing_ok=True)
    except OSError as exc:
        raise ReleaseError(f"{out} cannot be written: {exc}") from exc
    return copied
