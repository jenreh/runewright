"""Compile an ontology file into (1) the text a small model reads, (2) a JSON schema, (3) runic classes."""

from __future__ import annotations

import re
from collections import deque
from keyword import iskeyword
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

if TYPE_CHECKING:
    from runic.rag.models import Entity

NAME, REL = (
    re.compile(r"^[A-Z][A-Za-z0-9]{1,47}$"),
    re.compile(r"^[A-Z][A-Z0-9_]{1,47}$"),
)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Attribute(Strict):
    name: str
    type: Literal["text", "number", "date", "yes_no"]
    unit: str | None = None


class Metadata(Attribute):
    """A field of the project that is not part of the ontology, e.g. the customer of a document. A field of a document can be copied to its passages, so that a search can filter by it."""

    applies_to: list[Literal["document", "passage", "thing", "relation"]] = Field(
        min_length=1
    )  # the short word "on" is not possible, because YAML reads it as true


class Content(Strict):
    """How passages are cut and how much is shown around a hit. The content layer is always generated, also if this part is missing."""

    chunk_size: int = Field(1200, ge=200)
    before: int = Field(1, ge=0, le=5)
    after: int = Field(1, ge=0, le=5)
    language: str | None = (
        None  # of the word index, the first of `languages` if it is missing
    )


class EntityType(Strict):
    id: str
    name: str
    label: dict[str, str]
    definition: str
    not_: str | None = Field(None, alias="not")
    examples: list[str] = []
    parent: str | None = None
    abstract: bool = False
    key: str | None = None
    within: str | None = (
        None  # the name is only unique inside a thing of this type, e.g. output Q1 of a device
    )
    pattern: str | None = (
        None  # regular expression for names that code can find without the model, e.g. norm numbers
    )
    attributes: list[Attribute] = []
    status: Literal["proposed", "agreed", "rejected"]


class RelationType(Strict):
    id: str
    name: str
    label: dict[str, str]
    pairs: list[tuple[str, str]]
    definition: str
    attributes: list[Attribute] = []  # e.g. the quantity of a part
    status: Literal["proposed", "agreed", "rejected"]


class Question(Strict):
    id: str
    text: str
    priority: Literal["must", "should"]
    paths: list[list[str]] = []  # ways through the graph that can answer the question


RESERVED = {
    "id",
    "canonical_key",
    "name",
    "type",
    "description",
    "embedding",
    "source_chunk_ids",
    "labels",
}  # fields that every runic Entity already has
STANDARD = {
    "aliases",
    "alias_text",
    "method",
    "model",
    "confidence",
    "review",
    "ontology_version",
    "created_at",
    "updated_at",
    "passages",
    "sources",
    "quotes",
    "documents",
}  # metadata that every thing or relation gets
CONTENT_TYPES = {"Entity", "Chunk", "ContentDocument", "ContentSection", "ContentPage"}
CONTENT_RELATIONS = {
    "HAS_SECTION",
    "HAS_PAGE",
    "HAS_CHUNK",
    "NEXT_CHUNK",
    "MENTIONS",
    "RELATES_TO",
}
FIELD = re.compile(r"^[a-z][a-z0-9_]{0,47}$")


class OntologyFile(Strict):
    format: Literal["runewright/1"]
    id: str
    version: str
    main: str | None = (
        None  # the type of the thing that one document describes, e.g. Device for a manual
    )
    languages: list[str]
    questions: list[Question]
    types: list[EntityType]
    relations: list[RelationType]
    metadata: list[Metadata] = []
    content: Content = Content()

    @model_validator(mode="after")
    def check(self) -> OntologyFile:
        types = {t.name for t in self.types}
        for t in self.types:
            assert NAME.match(t.name), t.name
            assert t.parent is None or t.parent in types, t.parent
            assert t.key is None or t.key in {a.name for a in t.attributes}, (
                f"the key {t.key} of {t.name} is not one of its attributes"
            )
            assert not (taken := {a.name for a in t.attributes} & RESERVED), (
                f"{t.name} uses attribute names that runic already has: {sorted(taken)}"
            )
            if t.pattern is not None:
                re.compile(t.pattern)  # raises if the pattern is wrong
            assert t.within is None or (t.within in types and t.within != t.name), (
                f"{t.name} is identified within the unknown type {t.within}"
            )
        assert not (taken := types & CONTENT_TYPES), (
            f"these names belong to the content layer: {sorted(taken)}"
        )
        assert not (taken := {r.name for r in self.relations} & CONTENT_RELATIONS), (
            f"these relations belong to the content layer: {sorted(taken)}"
        )
        for owner, fields in [
            *((t.name, t.attributes) for t in self.types),
            *((r.name, r.attributes) for r in self.relations),
            ("metadata", self.metadata),
        ]:
            for a in fields:
                is_name = FIELD.match(a.name) and not iskeyword(a.name)
                assert is_name, f"{owner}: {a.name} cannot be a field name"
                assert a.name not in RESERVED | STANDARD, (
                    f"{owner}: {a.name} is a field that runic sets itself"
                )
        assert self.main is None or self.main in types, (
            f"the main type {self.main} is unknown"
        )
        for r in self.relations:
            assert REL.match(r.name), r.name
            assert {n for p in r.pairs for n in p} <= types, (
                f"{r.name} uses an unknown type"
            )
        # Every step of a path must exist, in either direction.
        for q, path in ((x, p) for x in self.questions for p in x.paths):
            steps = deque(path)
            while len(steps) >= 3:
                a, rel, b = steps[0], steps[1], steps[2]
                pairs = next((r.pairs for r in self.relations if r.name == rel), [])
                assert (a, b) in pairs or (b, a) in pairs, f"{q.id}: no {a} {rel} {b}"
                steps.popleft(), steps.popleft()
        return self

    def main_type(self) -> str:
        """The type of the thing that one document describes. Without `main` it is the type that owns most other types."""
        owners = [t.within for t in self.usable() if t.within]
        return self.main or (
            max(dict.fromkeys(owners), key=owners.count) if owners else ""
        )

    def usable(self) -> list[EntityType]:
        return [t for t in self.types if not t.abstract and t.status != "rejected"]

    def card(self) -> str:
        out = ["Entity types:"]
        out.extend(
            f"- {t.name}: {t.definition}"
            + (f" {t.not_}" if t.not_ else "")
            + (f" Example: {t.examples[0]}." if t.examples else "")
            for t in self.usable()
        )
        out += [
            "- Other: use this when no type fits.",
            "",
            "Allowed relations (source -> target). Use no others:",
        ]
        out += [
            f"- {r.name}: "
            + "; ".join(f"{a} -> {b}" for a, b in r.pairs)
            + f". {r.definition}"
            for r in self.relations
            if r.status != "rejected"
        ]
        attrs = [
            f"{t.name}.{a.name}" + (f" [{a.unit}]" if a.unit else "")
            for t in self.usable()
            for a in t.attributes
        ]
        return "\n".join(
            [*out, "", "These are attributes, never entities: " + ", ".join(attrs)]
        )

    def answer_schema(self) -> dict:
        def obj(p: dict) -> dict:
            return {
                "type": "object",
                "properties": p,
                "required": list(p),
                "additionalProperties": False,
            }

        s = {"type": "string"}
        value = (
            {"value": s}
            if any(a.name == "value" for t in self.usable() for a in t.attributes)
            else {}
        )
        ent = obj(
            {
                "name": s,
                "type": {**s, "enum": [t.name for t in self.usable()] + ["Other"]},
                **value,
                "quote": s,
            }
        )
        rel = obj(
            {
                "source": s,
                "rel_type": {**s, "enum": [r.name for r in self.relations]},
                "target": s,
                "quote": s,
            }
        )
        return obj(
            {
                "entities": {"type": "array", "items": ent},
                "relations": {"type": "array", "items": rel},
            }
        )

    def runic_classes(self) -> list[type[Entity]]:
        from runic.rag.models import Entity

        py = {"text": str, "number": float, "date": str, "yes_no": bool}
        return [
            type(
                t.name,
                (Entity,),
                {
                    "__module__": __name__,
                    "__doc__": t.definition,
                    "__annotations__": {
                        a.name: py[a.type] | None for a in t.attributes
                    },
                    **{a.name: None for a in t.attributes},
                },
                labels=["Entity", t.name],
                primary_label="Entity",
            )
            for t in self.usable()
        ]


def load(path: str | Path) -> OntologyFile:
    return OntologyFile.model_validate(yaml.safe_load(Path(path).read_text()))
