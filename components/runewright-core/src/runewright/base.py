"""The base class of all domain types."""

from pydantic import BaseModel, ConfigDict


class DomainModel(BaseModel):
    """Frozen, and unknown keys are refused, so a typing mistake is an error."""

    model_config = ConfigDict(frozen=True, extra="forbid")
