"""The hash of a file. It changes when the content of the file changes."""

import hashlib
from pathlib import Path


def file_hash(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
