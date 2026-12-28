"""The uploaded files on the disk of the server.

A file is found by the id of its project and by the hash of its content. The name
that a person gave it is only kept in the database.
"""

import hashlib
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import TracebackType
from typing import Final, Self

_INCOMING: Final = "incoming"


class IncomingFile:
    """A file that is being uploaded. It disappears unless it is kept."""

    def __init__(self, folder: Path, max_bytes: int) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self._file = NamedTemporaryFile(dir=folder, delete=False)  # noqa: SIM115
        self._hash = hashlib.sha256()
        self._max_bytes = max_bytes
        self.path = Path(self._file.name)
        self.size = 0

    @property
    def is_too_large(self) -> bool:
        """Whether the file is larger than allowed. The rest is then not written."""
        return self.size > self._max_bytes

    @property
    def hash(self) -> str:
        """The hash of the content."""
        return self._hash.hexdigest()

    def write(self, data: bytes) -> None:
        """Add the next part."""
        self.size += len(data)
        if not self.is_too_large:
            self._file.write(data)
            self._hash.update(data)

    def finish(self) -> None:
        """Write everything to the disk, so that the file can be read."""
        self._file.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        _type: type[BaseException] | None,
        _error: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        self._file.close()
        self.path.unlink(missing_ok=True)


class DocumentFiles:
    """Keeps the files of all projects."""

    def __init__(self, folder: Path, max_bytes: int) -> None:
        """Connect the folder. It is created with the first file."""
        self.folder = folder
        self._max_bytes = max_bytes

    def receive(self) -> IncomingFile:
        """Begin with a new file."""
        return IncomingFile(self.folder / _INCOMING, self._max_bytes)

    def find(self, project_id: int, hash_: str, ending: str) -> Path:
        """Return where a file is kept."""
        return self.folder / str(project_id) / f"{hash_}{ending}"

    def keep(self, incoming: IncomingFile, project_id: int, ending: str) -> None:
        """Move an uploaded file to its place."""
        place = self.find(project_id, incoming.hash, ending)
        place.parent.mkdir(parents=True, exist_ok=True)
        incoming.path.replace(place)

    def delete(self, project_id: int, hash_: str, ending: str) -> None:
        """Delete a file."""
        self.find(project_id, hash_, ending).unlink(missing_ok=True)

    def delete_project(self, project_id: int) -> None:
        """Delete all files of a project."""
        folder = self.folder / str(project_id)
        if folder.exists():
            shutil.rmtree(folder)
