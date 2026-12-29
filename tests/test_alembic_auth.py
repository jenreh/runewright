"""The project migration history must not recreate AppKit-owned tables."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_project_upgrade_does_not_create_appkit_auth_tables() -> None:
    sql = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout

    assert "CREATE TABLE projects" in sql
    assert "CREATE TABLE auth_users" not in sql
