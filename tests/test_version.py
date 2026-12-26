"""The release command must find the version in every file that shows it."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
BUMPVERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
    "tool"
]["bumpversion"]


def test_each_file_has_the_current_version() -> None:
    version = BUMPVERSION["current_version"]
    missing = []
    for entry in BUMPVERSION["files"]:
        text = (ROOT / entry["filename"]).read_text(encoding="utf-8")
        search = entry["search"].replace("{current_version}", version)
        pattern = search if entry.get("regex") else re.escape(search)
        if not re.search(pattern, text, re.MULTILINE):
            missing.append(f"{entry['filename']}: {search}")

    assert missing == []


def test_release_command_changes_the_readme_and_the_configuration() -> None:
    files = {entry["filename"] for entry in BUMPVERSION["files"]}

    assert files == {"README.md", "configuration/config.yaml", "pyproject.toml"}
