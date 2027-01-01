"""The settings of the runs."""

from pathlib import Path

from appkit_commons.configuration.base import BaseConfig
from pydantic import PositiveFloat, PositiveInt
from pydantic_settings import SettingsConfigDict


class RunsConfig(BaseConfig):
    """Where a run keeps its answers, and how much it may cost.

    An administrator sets up the models themselves in the app.
    """

    # Without the prefix, the variable FOLDER of the computer would be read.
    model_config = SettingsConfigDict(env_prefix="app_runs_")

    folder: Path = Path("runs")
    """The answers of the models, so that none is paid twice. They quote documents.

    Relative to the data folder that the server gives to Runewright.
    """

    cost_limit: PositiveFloat = 5
    """The limit of a new run in dollars. An editor can change it for each run."""

    passages_at_once: PositiveInt = 4

    local_hosts: list[str] = []
    """Computers besides this one that may get the text of a local project."""

    starts_worker: bool = True
    """Turn this off if ``python -m runewright_app.worker`` runs as a service of its own."""
