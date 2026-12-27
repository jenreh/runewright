"""What a release must hold, as in sections 7 and 8 of the concept. Pure code."""

import re
from datetime import date as Date  # noqa: N812 - a field of the release is named date

import yaml

from runewright.base import DomainModel
from runewright.correcting import Correction, RelationRef, active
from runewright.ontology import Ontology, find_problems
from runewright.testing import Report

# It starts with a digit, so it can never leave the folder of the releases.
_VERSION = re.compile(r"\d[\w.+-]{0,39}")


class ReleaseError(Exception):
    """A release cannot be written or exported."""


class Release(DomainModel):
    """The note about one release, ``release.yaml``."""

    version: str
    number: int  # counts the releases, so the newest one is known
    date: Date
    last_correction: str = ""
    reason: str = ""  # why it was released although the test does not allow it
    model: str = ""  # that was tested


def check_version(version: str) -> None:
    if not _VERSION.fullmatch(version):
        raise ReleaseError(f"{version!r} is not a version, e.g. 1.0.0")


def with_version(text: str, version: str) -> str:
    """Return the ontology file with *version*, and with its comments."""
    # The parser finds the value, however the key and the value are written.
    root = yaml.compose(text)
    for key, value in root.value if root else []:
        if key.value == "version":
            start, end = value.start_mark.index, value.end_mark.index
            rest = text[start:end][len(text[start:end].rstrip()) :] + text[end:]
            return f'{text[:start]}"{version}"{rest}'
    return text


def untested(ontology: Ontology, report: Report | None) -> str:
    """Return why the test does not allow a release, or an empty text."""
    if report is None:
        return "there is no test report: run 'runewright test --report'"
    if report.digest != ontology.digest():
        return "the test report is for another state of the ontology"
    if not report.passed:
        return "the test misses a limit"
    return ""


def errors(ontology: Ontology) -> list[str]:
    """Return the errors in the structure, which no reason overrides."""
    return [f.message for f in find_problems(ontology) if f.severity == "error"]


def _count(number: int, word: str) -> str:
    return f"{number} {word}{'' if number == 1 else 's'}"


def _ids(entry: Correction) -> set[str]:
    """Return the ids of all types and relations that *entry* names."""
    found: set[str] = set()
    for fact in entry.facts():
        if isinstance(fact, RelationRef):
            found |= {fact.relation, fact.start.type, fact.end.type}
        else:
            found.add(fact.type)
    return found


def remarks(ontology: Ontology, log: list[Correction]) -> list[str]:
    """Return what a person should know before the release goes out."""
    standing = active(log)
    found = []
    unsourced = sum(e.source is None for e in standing)
    if unsourced:
        found.append(f"{_count(unsourced, 'correction')} without a source")
    known = {item.id for item in [*ontology.types, *ontology.relations]}
    lost = sum(not _ids(e) <= known for e in standing)
    if lost:
        found.append(f"{_count(lost, 'correction')} without a type in the ontology")
    types = sum(t.status == "proposed" for t in ontology.types)
    relations = sum(r.status == "proposed" for r in ontology.relations)
    if types or relations:
        found.append(
            f"{_count(types, 'type')} and {_count(relations, 'relation')} "
            "are still proposed"
        )
    return found
