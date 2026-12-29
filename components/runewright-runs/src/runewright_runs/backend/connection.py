"""The model of a run, and the folders with the answers of each project."""

import shutil
from collections.abc import Callable
from decimal import Decimal

from runewright.models import CallStore, StructuredModel, connect
from runewright_models import ModelService

from runewright_runs.backend.models import Job
from runewright_runs.configuration import RunsConfig


class Models:
    """Connects a run with the model that a person has chosen for it."""

    def __init__(self, models: ModelService, settings: RunsConfig) -> None:
        """Take the models of the app, and keep the answers where the settings say."""
        self._models = models
        self._folder = settings.folder
        self._local_hosts = settings.local_hosts

    async def connect(
        self, job: Job, on_cost: Callable[[Decimal], None] = lambda _: None
    ) -> StructuredModel:
        """Return the model of a run. It says what each answer costs.

        Raise ``ModelError`` if the project cannot use it, or cannot use it any more.
        """
        spec = await self._models.find(job.model, job.profile)
        return StructuredModel(
            connect(spec, self._local_hosts),
            spec.key,
            CallStore(self._folder / str(job.project_id)),
            on_cost=on_cost,
            price=spec.price,
        )

    def delete_project(self, project_id: int) -> None:
        """Delete all answers of a project."""
        folder = self._folder / str(project_id)
        if folder.exists():
            shutil.rmtree(folder)
