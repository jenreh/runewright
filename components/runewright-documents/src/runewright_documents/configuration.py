"""The settings of the documents."""

from pathlib import Path

from appkit_commons.configuration.base import BaseConfig
from pydantic import PositiveInt
from pydantic_settings import SettingsConfigDict


class DocumentsConfig(BaseConfig):
    """Where the files are kept, and how large and how many they may be."""

    # Without the prefix, the variable FOLDER of the computer would be read.
    model_config = SettingsConfigDict(env_prefix="app_documents_")

    folder: Path = Path(".runewright/documents")
    """Outside of the public folders of Reflex, which need no session."""

    max_megabytes: PositiveInt = 100
    """For one file."""

    max_files: PositiveInt = 500
    """For one project."""

    @property
    def max_bytes(self) -> int:
        """The largest file in bytes."""
        return self.max_megabytes * 1024 * 1024
