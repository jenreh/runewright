"""The models that a run can use, with their services, keys and prices.

The worker imports this package too, so nothing here may load Reflex.
"""

from typing import Final

from runewright_models.backend.entities import LanguageModelEntity
from runewright_models.backend.models import (
    LanguageModel,
    ModelEntry,
    ModelRefusedError,
    Problem,
)
from runewright_models.backend.services import ModelService
from runewright_models.backend.words import model_label

MODELS_PAGE: Final = "/admin/models"
"""The address of the page on which administrators set up the models."""

__all__ = [
    "MODELS_PAGE",
    "LanguageModel",
    "LanguageModelEntity",
    "ModelEntry",
    "ModelRefusedError",
    "ModelService",
    "Problem",
    "model_label",
]
