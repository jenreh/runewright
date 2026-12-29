"""The settings of the runs."""

from pathlib import Path

from appkit_commons.configuration.base import BaseConfig
from pydantic import PositiveFloat, PositiveInt
from pydantic_settings import SettingsConfigDict
from runewright.models import DEFAULT_MODEL


class RunsConfig(BaseConfig):
    """Which models read the documents, and how much a run may cost."""

    # Without the prefix, the variable FOLDER of the computer would be read.
    model_config = SettingsConfigDict(env_prefix="app_runs_")

    folder: Path = Path(".runewright/runs")
    """The answers of the models, so that none is paid twice. They quote documents."""

    cost_limit: PositiveFloat = 5
    """The limit of a new run in dollars. An editor can change it for each run."""

    passages_at_once: PositiveInt = 4

    cloud_model: str = DEFAULT_MODEL
    """For projects whose customer has agreed to the provider."""

    local_model: str = ""
    """For all other projects. Without it, they can start no run."""

    local_url: str = ""
    local_hosts: list[str] = []
    """Computers besides this one that may get the text of a local project."""

    starts_worker: bool = True
    """Turn this off if ``python -m app.worker`` runs as a service of its own."""
