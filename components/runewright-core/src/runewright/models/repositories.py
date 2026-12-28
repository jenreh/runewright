"""Stored answers, so a stopped test continues and costs nothing twice."""

from pathlib import Path


class CallStore:
    """One JSON file for each call, named by the hash of its input."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def get(self, key: str) -> str | None:
        path = self._folder / f"{key}.json"
        return path.read_text(encoding="utf-8") if path.exists() else None

    def put(self, key: str, answer: str) -> None:
        self._folder.mkdir(parents=True, exist_ok=True)
        path = self._folder / f"{key}.json"
        partial = path.with_suffix(".part")
        partial.write_text(answer, encoding="utf-8")
        partial.replace(path)
