"""The output format that a model must follow, built from an ontology.

It is the same format that runic builds, so a test with it says something about
what runs later.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, create_model

from runewright.ontology.domain import Ontology

OTHER_TYPE = "Other"


class _Found(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _one_of(names: list[str]) -> Any:
    return Literal.__getitem__(tuple(names))


def _list_of(item: Any) -> Any:
    return list.__class_getitem__(item)


def output_model(ontology: Ontology) -> type[BaseModel]:
    """Return the output format for *ontology*.

    A file whose things only have a ``value`` gets one field for it, because a
    small model fills a flat format better than a nested one.
    """
    types, relations = ontology.usable_types(), ontology.usable_relations()
    of_types = {a.name for t in types for a in ontology.attributes_of(t.name)}
    names = sorted(of_types | {a.name for r in relations for a in r.attributes})
    values: dict[str, Any] = {}
    on_relations: dict[str, Any] = {}
    if of_types == {"value"}:
        values = {"value": (str, ...)}
    elif names:
        found_value = create_model(
            "FoundValue",
            __base__=_Found,
            name=(_one_of(names), ...),
            value=(str, ...),
        )
        values = {"attributes": (_list_of(found_value), ...)}
        if any(r.attributes for r in relations):
            on_relations = values
    thing = create_model(
        "FoundThing",
        __base__=_Found,
        name=(str, ...),
        type=(_one_of([*(t.name for t in types), OTHER_TYPE]), ...),
        **values,
        quote=(str, ...),
    )
    relation = create_model(
        "FoundRelation",
        __base__=_Found,
        source=(str, ...),
        rel_type=(_one_of([r.name for r in relations] or ["NONE"]), ...),
        target=(str, ...),
        **on_relations,
        quote=(str, ...),
    )
    return create_model(
        "Found",
        __base__=_Found,
        entities=(_list_of(thing), ...),
        relations=(_list_of(relation), ...),
    )
