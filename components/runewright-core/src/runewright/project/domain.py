"""The settings of one project."""

from pydantic import Field

from runewright.base import DomainModel
from runewright.models import Profile
from runewright.ontology import Question


class ProjectError(Exception):
    """A project cannot be created or its file is wrong."""


class Project(DomainModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9-]*$")
    profile: Profile  # fixed when the project is created
    languages: list[str] = Field(min_length=1)
    customer_agreed: bool = False  # that a hosted model reads the documents
    questions: list[Question] = Field(default_factory=list)
