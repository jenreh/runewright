"""Files that a person uploads."""

import logging
from collections.abc import AsyncGenerator
from pathlib import PurePath
from typing import Any, Final

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from reflex.event import EventSpec
from runewright_ui.texts import text

from runewright_documents.backend.models import UploadProblem
from runewright_documents.state.documents_state import DocumentsState
from runewright_documents.state.preview_state import PreviewState

logger = logging.getLogger(__name__)

_REFUSED: Final = {
    "file-invalid-type": UploadProblem.UNKNOWN_TYPE,
    "file-too-large": UploadProblem.TOO_LARGE,
}
"""The reasons for which the browser does not send a file."""


def _refused(name: str, problem: UploadProblem) -> EventSpec:
    return rx.toast.warning(name, description=text(f"documents.problem.{problem}"))


class UploadState(DocumentsState):
    """How far an upload is."""

    is_uploading: bool = False
    percent: int = 0

    @rx.event
    def show_progress(self, progress: dict[str, Any]) -> None:
        """Show how much the browser has sent. It calls this again and again."""
        part = progress.get("progress") or 0
        self.is_uploading = part < 1
        self.percent = round(100 * part)

    @rx.event
    def refuse(self, files: list[dict[str, Any]]) -> list[EventSpec]:
        """Say why the browser did not send some files."""
        return [
            _refused(PurePath(file["file"]["path"]).name, _REFUSED[error["code"]])
            for file in files
            for error in file["errors"]
            if error["code"] in _REFUSED
        ]

    @rx.event(background=True)
    @is_authenticated
    async def receive(self, chunks: rx.UploadChunkIterator) -> AsyncGenerator[Any]:
        """Take the files while they arrive, and say which ones were refused."""
        try:
            async for outcome in self._service.upload(self.user_id, self.slug, chunks):
                if outcome.problem:
                    yield _refused(outcome.name, outcome.problem)
        except Exception:
            logger.exception("Failed to take an upload")
            yield rx.toast.error(text("error.save"))
        async with self:
            self.is_uploading = False
            was_empty = not self.count
            await self._load()
        if self.is_reading:
            # The first documents of a project open at once.
            yield PreviewState.load_page if was_empty else PreviewState.read_waiting
