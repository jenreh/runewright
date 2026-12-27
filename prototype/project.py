"""Settings of one project. The run folder runs/<project> or runs/<project>.<name> belongs to projects/<project>."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

LANGUAGE = {
    "de": "German",
    "en": "English",
    "fr": "French",
    "es": "Spanish",
    "it": "Italian",
    "nl": "Dutch",
    "pt": "Portuguese",
    "da": "Danish",
}


def folder(run: Path) -> Path:
    return Path(__file__).parent / "projects" / run.name.split(".")[0]


def read(run: Path, name: str) -> Any:
    file = folder(run) / name
    return yaml.safe_load(file.read_text()) if file.exists() else None


def settings(run: Path) -> dict:
    """A profile in the run folder wins, so a discovery can be tested with a profile that nobody has corrected."""
    project = read(run, "project.yaml")
    if (own := run / "profile.yaml").exists():
        project["profile"] = yaml.safe_load(own.read_text())
    return project


def spoken(e: dict, project: dict) -> str:
    """The language of a record is the main language of its document."""
    return LANGUAGE[
        e["main_language"]
        if e.get("main_language", "?") in LANGUAGE
        else project["language"]
    ]


def fill(prompt: str, project: dict, **more) -> str:
    """Puts the words of the profile into a prompt. Curly brackets that are not words of the profile stay as they are."""
    for k, v in {**project["profile"], **more}.items():
        prompt = prompt.replace("{" + k + "}", str(v))
    return prompt.replace(" a English", " an English").replace(
        " a Italian", " an Italian"
    )
