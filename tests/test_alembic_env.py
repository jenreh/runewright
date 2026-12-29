"""alembic/env.py: Reflex's template with the project's own exclusions."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from reflex.utils import migrations

ROOT = Path(__file__).parent.parent

# Runs in its own process, because loading the app fills global registries.
CHECK = """
from alembic import command
from alembic.config import Config

command.check(Config("alembic.ini"))
"""


def _database_at_head(path: Path, *statements: str) -> str:
    head = ScriptDirectory.from_config(Config(ROOT / "alembic.ini")).get_current_head()
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE alembic_version (version_num VARCHAR(32))")
        connection.execute("INSERT INTO alembic_version VALUES (?)", (head,))
        for statement in statements:
            connection.execute(statement)
    return f"sqlite:///{path}"


def test_alembic_env_is_the_reflex_template() -> None:
    assert migrations.env_kind() == "template"


def test_schema_check_covers_the_app_but_not_foreign_tables(tmp_path: Path) -> None:
    url = _database_at_head(tmp_path / "check.db", "CREATE TABLE stranger (id INTEGER)")

    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", CHECK],
        cwd=ROOT,
        env={**os.environ, "REFLEX_DB_URL": url},
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stdout + result.stderr

    assert "Table('projects'" in output
    assert "Table('runs'" in output
    assert "Table('auth_users'" not in output
    assert "stranger" not in output
