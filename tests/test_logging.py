"""Logging of the running app, which Alembic's schema check must not change."""

import subprocess
import sys
from configparser import ConfigParser
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent

# Loads alembic/env.py offline through Reflex, as `reflex db` and the app do.
RUN_ENV = """
import logging
from reflex.utils import migrations

logging.basicConfig(level=logging.WARNING, format="app %(message)s")
migrations.run("stamp", "head", "--sql")
root = logging.getLogger()
print(logging.getLevelName(root.level), root.handlers[0].formatter._fmt)
"""


def _python(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        [sys.executable, *args], cwd=ROOT, capture_output=True, text=True, check=True
    )


def test_alembic_env_keeps_the_logging_of_the_app() -> None:
    output = _python("-c", RUN_ENV).stdout

    assert output.splitlines()[-1] == "WARNING app %(message)s"


def test_alembic_cli_logs_the_migration_but_not_the_configuration() -> None:
    result = _python("-m", "alembic", "upgrade", "head", "--sql")
    output = result.stdout + result.stderr

    assert "Context impl" in output
    assert "Application configuration initialized" not in output


@pytest.mark.parametrize("name", ["logging.yaml", "logging.prod.yaml"])
@pytest.mark.parametrize(
    "logger",
    [
        "alembic.autogenerate.compare",
        "alembic.ddl.postgresql",
        "alembic.runtime.plugins",
    ],
)
def test_schema_check_is_quiet(name: str, logger: str) -> None:
    config = yaml.safe_load((ROOT / "configuration" / name).read_text())

    assert config["loggers"][logger]["level"] == "WARNING"


def test_cli_leaves_out_the_owned_sequences() -> None:
    config = ConfigParser(interpolation=None)
    config.read(ROOT / "alembic.ini")

    loggers = config["loggers"]["keys"].split(",")
    assert "alembic_ddl" in loggers
    assert config["logger_alembic_ddl"]["qualname"] == "alembic.ddl.postgresql"
    assert config["logger_alembic_ddl"]["level"] == "WARNING"
