"""Logging of the running app, which Alembic's schema check must not change."""

import subprocess
import sys
from configparser import ConfigParser
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent

# Loads alembic/env.py offline, so no database is needed.
RUN_ENV = """
import logging
from alembic import command
from alembic.config import Config

if {configured}:
    logging.basicConfig(level=logging.WARNING, format="app %(message)s")
command.stamp(Config("alembic.ini"), "head", sql=True)
root = logging.getLogger()
print(logging.getLevelName(root.level), root.handlers[0].formatter._fmt)
"""


def _root_logging_after_env(*, configured: bool) -> str:
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", RUN_ENV.format(configured=configured)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.splitlines()[-1]


def test_alembic_env_keeps_the_logging_of_the_app() -> None:
    assert _root_logging_after_env(configured=True) == "WARNING app %(message)s"


def test_alembic_env_sets_up_logging_for_the_cli() -> None:
    assert (
        _root_logging_after_env(configured=False)
        == "INFO %(levelname)s: %(name)s %(message)s"
    )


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
