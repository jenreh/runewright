"""Settings of Runewright, in the section ``app`` if it runs alone."""

from pathlib import Path
from typing import Self

from appkit_commons.configuration.base import BaseConfig
from runewright_documents.configuration import DocumentsConfig
from runewright_runs.configuration import RunsConfig


class RunewrightConfig(BaseConfig):
    """The settings of the packages that have some."""

    documents: DocumentsConfig = DocumentsConfig()
    runs: RunsConfig = RunsConfig()

    def below(self, data: Path) -> Self:
        """Return the settings with the whole path of each folder.

        A folder with an absolute path stays where it is.
        """
        parts = {"documents": self.documents, "runs": self.runs}
        return self.model_copy(
            update={
                name: part.model_copy(update={"folder": data.resolve() / part.folder})
                for name, part in parts.items()
            }
        )
