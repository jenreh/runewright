"""Weaknesses of a draft that the format itself allows."""

from typing import Literal

from runewright.base import DomainModel
from runewright.ontology.domain import Ontology

MAX_TYPES = 15
MAX_RELATIONS = 20
MAX_LEVELS = 2


class Finding(DomainModel):
    severity: Literal["error", "warning"]
    code: str
    message: str


def _error(code: str, message: str) -> Finding:
    return Finding(severity="error", code=code, message=message)


def _warning(code: str, message: str) -> Finding:
    return Finding(severity="warning", code=code, message=message)


def find_problems(ontology: Ontology) -> list[Finding]:
    """Return what makes *ontology* weak."""
    types, relations = ontology.usable_types(), ontology.usable_relations()
    related = {end for r in relations for pair in r.pairs for end in pair}
    used = {step for q in ontology.questions for p in q.paths for step in p[1::2]}
    found = [
        _error("type_without_relation", f"{t.name} has no relation")
        for t in types
        if related.isdisjoint(ontology.labels_of(t.name))
    ]
    found += [
        _warning("relation_without_path", f"{r.name}: no question path uses it")
        for r in relations
        if r.name not in used
    ]
    found += [
        _error("question_without_path", f"{q.id}: no path through the graph")
        for q in ontology.questions
        if q.priority == "must" and not q.paths
    ]
    found += [
        _error(
            "hierarchy_too_deep",
            f"{t.name}: more than {MAX_LEVELS} levels",
        )
        for t in types
        if len(ontology.labels_of(t.name)) - 1 > MAX_LEVELS
    ]
    if len(types) > MAX_TYPES:
        found.append(
            _warning("too_many_types", f"{len(types)} types, more than {MAX_TYPES}")
        )
    if len(relations) > MAX_RELATIONS:
        found.append(
            _warning(
                "too_many_relations",
                f"{len(relations)} relations, more than {MAX_RELATIONS}",
            )
        )
    return found
