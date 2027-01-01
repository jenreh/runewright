"""The pages of a project and their addresses."""

import re
from enum import StrEnum
from typing import NamedTuple


class Tab(StrEnum):
    """The pages that every project has, in the order of the header.

    ``SHARE`` has no tab but a button, because only owners see it.
    """

    DOCUMENTS = "documents"
    WORKBENCH = "workbench"
    ONTOLOGY = "ontology"
    DECISIONS = "decisions"
    RUNS = "runs"
    SHARE = "share"


class Place(NamedTuple):
    """The project and the page that a person has open."""

    slug: str
    tab: Tab


_ADDRESS = re.compile(rf"/p/([^/]+)/({'|'.join(Tab)})(?:/\d+)?/?")


def place_of(path: str) -> Place | None:
    """Return the place for the *path* of an address."""
    match = _ADDRESS.fullmatch(path)
    return Place(match[1], Tab(match[2])) if match else None
