"""Projects, the people in them and the rules that need no database."""

import re
import unicodedata
from collections.abc import Container
from datetime import datetime
from enum import StrEnum
from itertools import count
from typing import Annotated, Final, Self

from pydantic import ConfigDict, Field, model_validator
from runewright.base import DomainModel
from runewright.models import Profile

ENOUGH_QUESTIONS: Final = 5
"""With so many questions a project can begin."""

LONGEST_QUESTION: Final = 500

_LONGEST_SLUG: Final = 40
_GERMAN: Final = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})

type Question = Annotated[str, Field(min_length=1, max_length=LONGEST_QUESTION)]


class Role(StrEnum):
    """What a member may do. Each role includes the ones before it."""

    READER = "reader"
    EDITOR = "editor"
    OWNER = "owner"

    def covers(self, needed: Role) -> bool:
        """Whether this role is enough where *needed* is asked for."""
        order = list(Role)
        return order.index(self) >= order.index(needed)


class NewProject(DomainModel):
    """What a person enters to create a project."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    questions: list[Question] = Field(min_length=ENOUGH_QUESTIONS, max_length=100)
    languages: list[str] = Field(min_length=1)
    profile: Profile
    customer_agreed: bool = False

    @model_validator(mode="after")
    def _a_hosted_model_needs_the_agreement(self) -> Self:
        if self.profile == "cloud" and not self.customer_agreed:
            raise ValueError("the customer has not agreed to a hosted model")
        return self


class Project(DomainModel):
    """A project, as one of its members sees it."""

    slug: str
    name: str
    questions: list[str]
    languages: list[str]
    profile: Profile
    role: Role
    documents: int = 0
    pages: int = 0
    """The pages of all its documents."""


class Member(DomainModel):
    """A person in a project."""

    project: str
    user_id: int
    name: str
    email: str
    role: Role
    joined: datetime
    open_page: str
    """The page that the person has open now, or nothing."""


class Visitor(DomainModel):
    """A person who has a project open now."""

    user_id: int
    name: str
    page: str


class ProjectNotFoundError(Exception):
    """There is no such project, or the person may not do this in it.

    Both have the same answer, so nobody learns which projects exist.
    """

    def __init__(self) -> None:
        super().__init__("There is no such project")


class Refusal(StrEnum):
    """Why an owner cannot do something in their own project."""

    UNKNOWN_PERSON = "unknown_person"
    ALREADY_MEMBER = "already_member"
    LAST_OWNER = "last_owner"
    WRONG_NAME = "wrong_name"


class ProjectRefusedError(Exception):
    """The person has the right to do this, but it breaks a rule."""

    def __init__(self, reason: Refusal) -> None:
        super().__init__(reason)
        self.reason = reason


def _slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.lower().translate(_GERMAN))
    ascii_only = text.encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    if not slug[:1].isalpha():
        slug = f"project-{slug}"
    return slug[:_LONGEST_SLUG].strip("-")


def free_slug(name: str, taken: Container[str]) -> str:
    """Return the part of the address that stands for a project with this *name*."""
    slug = _slug(name)
    if slug not in taken:
        return slug
    return next(s for n in count(2) if (s := f"{slug}-{n}") not in taken)
