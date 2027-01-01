"""The app as a plugin of appkit-host."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SITE_ROUTES = {"/login", "/profile", "/admin/users"}
"""Pages of the server, which are the same for all apps."""


@pytest.fixture(scope="module")
def loaded(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """The plugin below ``/runewright``, in a folder without any settings."""
    folder = tmp_path_factory.mktemp("host")
    result = subprocess.run(  # noqa: S603
        [sys.executable, str(Path(__file__).with_name("plugin_in_host.py")), "data"],
        cwd=folder,
        env={
            "PATH": os.environ["PATH"],
            "HOME": str(folder),
            "PYTHON_DOTENV_DISABLED": "1",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr[-3000:]
    return json.loads(result.stdout.splitlines()[-1])


def test_every_module_can_be_imported_without_settings(loaded: dict[str, Any]) -> None:
    assert "runewright_app.worker" in loaded["modules"]
    assert "runewright_documents.pages" in loaded["modules"]


def test_the_plugin_follows_the_contract(loaded: dict[str, Any]) -> None:
    assert loaded["problems"] == []


def test_no_page_leads_out_of_the_app(loaded: dict[str, Any]) -> None:
    allowed = ("/runewright/", "/external/", *SITE_ROUTES)
    outside = {
        address
        for addresses in loaded["addresses"].values()
        for address in addresses
        if not address.startswith(allowed)
    }

    # The ends of addresses that the browser puts together
    assert outside == {
        "/documents",
        "/workbench",
        "/ontology",
        "/decisions",
        "/runs",
        "/runs/",
        "/share",
    }
    assert "/runewright/p/" in loaded["addresses"]["/projects"]


def test_the_app_has_the_same_pages_as_alone(loaded: dict[str, Any]) -> None:
    tabs = ["documents", "workbench", "ontology", "decisions", "runs", "share"]

    assert set(loaded["addresses"]) - {"/design"} == {
        "/",
        "/projects",
        "/admin/models",
        "/p/[project_slug]/runs/[run_number]",
        *(f"/p/[project_slug]/{tab}" for tab in tabs),
    }


def test_the_styles_are_part_of_the_packages(loaded: dict[str, Any]) -> None:
    names = [
        sheet.rpartition("/")[2].partition("?")[0] for sheet in loaded["stylesheets"]
    ]

    assert names == ["tokens.css", "runewright.css"]


def test_the_roles_belong_to_the_app(loaded: dict[str, Any]) -> None:
    assert loaded["roles"] == ["runewright_user", "runewright_project_manager"]
