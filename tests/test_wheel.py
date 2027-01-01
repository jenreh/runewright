"""What other programs get when they install the app."""

import subprocess
import zipfile
from importlib.metadata import entry_points
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def files(tmp_path_factory: pytest.TempPathFactory) -> set[str]:
    folder = tmp_path_factory.mktemp("wheel")
    subprocess.run(  # noqa: S603
        ["uv", "build", "--wheel", "--out-dir", str(folder), str(ROOT)],  # noqa: S607
        check=True,
        capture_output=True,
    )
    return set(zipfile.ZipFile(next(folder.glob("*.whl"))).namelist())


def test_the_wheel_contains_pages_and_revisions(files: set[str]) -> None:
    assert {
        "runewright_app/main.py",
        "runewright_app/icon.svg",
        "runewright_app/migrations/versions/2026_12_28_projects.py",
    } <= files


def test_a_host_finds_the_plugin() -> None:
    (entry,) = entry_points(group="appkit.apps", name="runewright")

    assert entry.value == "runewright_app.plugin:plugin"


def test_the_wheel_has_only_the_package_of_the_app(files: set[str]) -> None:
    """A second top-level package such as `app` would collide with other apps."""
    names = {name.partition("/")[0] for name in files}

    assert {name for name in names if not name.endswith(".dist-info")} == {
        "runewright_app"
    }
