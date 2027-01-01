"""Logging of the running app, which Alembic's schema check must not change."""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent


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
