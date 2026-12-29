"""The models of the projects, and the folders with their answers."""

import shutil
from collections.abc import Callable
from decimal import Decimal

from runewright.models import CallStore, StructuredModel, build_model

from runewright_runs.configuration import RunsConfig


class Models:
    """The model for each profile of a project."""

    def __init__(self, settings: RunsConfig) -> None:
        """Read the settings. A local address must be allowed."""
        self._folder = settings.folder
        self._models = {"cloud": build_model("cloud", settings.cloud_model)}
        if settings.local_model:
            self._models["local"] = build_model(
                "local",
                settings.local_model,
                settings.local_url,
                settings.local_hosts,
            )

    @property
    def names(self) -> dict[str, str]:
        """The name of the model for each profile. An empty one is not set."""
        return {"local": ""} | {key: name for key, (_, name) in self._models.items()}

    def connect(
        self,
        profile: str,
        project_id: int,
        on_cost: Callable[[Decimal], None] = lambda _: None,
    ) -> StructuredModel:
        """Return the model of a project. It says what each answer costs."""
        model, name = self._models[profile]
        store = CallStore(self._folder / str(project_id))
        return StructuredModel(model, name, store, on_cost=on_cost)

    def delete_project(self, project_id: int) -> None:
        """Delete all answers of a project."""
        folder = self._folder / str(project_id)
        if folder.exists():
            shutil.rmtree(folder)
