"""The content of an ontology file and the checks of its format.

The format and the checks follow runic (``runic/rag/ontology/file.py``), so a file
that Runewright accepts is a file that runic loads.
"""

import hashlib
import re
from itertools import pairwise
from keyword import iskeyword
from typing import Literal, Self

from pydantic import Field, model_validator

from runewright.base import DomainModel

_ONTOLOGY_ID = re.compile(r"[a-z][a-z0-9-]*")
_TYPE_NAME = re.compile(r"[A-Z][A-Za-z0-9]{1,47}")
_RELATION_NAME = re.compile(r"[A-Z][A-Z0-9_]{1,47}")
_FIELD_NAME = re.compile(r"[a-z][a-z0-9_]{0,47}")

# Fields that runic sets itself on things, chunks, documents and relations.
_RUNIC_FIELDS = frozenset(
    [
        "aliases",
        "alias_text",
        "canonical_key",
        "chunks",
        "confidence",
        "corrections",
        "created_at",
        "described_by",
        "description",
        "document_names",
        "document_relations",
        "documents",
        "elements",
        "embedding",
        "embedding_model",
        "extraction_status",
        "extraction_subject",
        "id",
        "kind",
        "labels",
        "language",
        "many_things",
        "media_type",
        "mentions",
        "method",
        "model",
        "name",
        "ontology_version",
        "own_text",
        "page",
        "pages",
        "passages",
        "previous",
        "following",
        "quotes",
        "referenced_elements",
        "referenced_sections",
        "rel_type",
        "related",
        "related_documents",
        "review",
        "section_path",
        "sections",
        "seq",
        "source",
        "source_chunk",
        "source_chunk_ids",
        "sources",
        "text",
        "text_hash",
        "title",
        "type",
        "updated_at",
        "value_sources",
    ]
)
_RUNIC_TYPES = frozenset(
    [
        "Entity",
        "Chunk",
        "ContentDocument",
        "ContentSection",
        "ContentElement",
        "ContentPage",
        "EntityCommunity",
    ]
)
_RUNIC_RELATIONS = frozenset(
    [
        "HAS_SECTION",
        "HAS_ELEMENT",
        "HAS_PAGE",
        "HAS_CHUNK",
        "NEXT_SECTION",
        "NEXT_ELEMENT",
        "NEXT_CHUNK",
        "CROSS_REFERENCES",
        "RELATED_DOCUMENT",
        "MENTIONS",
        "RELATES_TO",
        "HAS_SUBCOMMUNITY",
        "HAS_COMMUNITY_MEMBER",
    ]
)
# runic compares these with a day, to leave out documents that are not valid.
_VALIDITY = frozenset(["valid_from", "valid_to"])

type Status = Literal["proposed", "agreed", "rejected"]
type AttributeType = Literal["text", "number", "date", "yes_no"]


def is_reserved_field(name: str) -> bool:
    """Return whether runic or Python use *name* itself."""
    return name in _RUNIC_FIELDS or iskeyword(name)


def is_type_name(name: str) -> bool:
    """Return whether a type may have *name*."""
    return bool(_TYPE_NAME.fullmatch(name)) and name not in _RUNIC_TYPES


def is_relation_name(name: str) -> bool:
    """Return whether a relation may have *name*."""
    return bool(_RELATION_NAME.fullmatch(name)) and name not in _RUNIC_RELATIONS


def is_field_name(name: str) -> bool:
    """Return whether an attribute may have *name*."""
    return bool(_FIELD_NAME.fullmatch(name)) and not is_reserved_field(name)


class Attribute(DomainModel):
    """A value that belongs to a thing or a relation, e.g. a pressure in bar."""

    name: str
    type: AttributeType
    unit: str | None = None


class MetadataField(Attribute):
    """A field of the project that no document states, e.g. the customer.

    ``passage`` is the older word for ``chunk``, and runic reads both.
    """

    applies_to: list[Literal["document", "chunk", "passage", "thing", "relation"]] = (
        Field(min_length=1)
    )


class ContentRules(DomainModel):
    """How passages are cut and how much text is shown around a hit."""

    chunk_size: int = Field(default=1200, ge=200)
    before: int = Field(default=1, ge=0, le=5)
    after: int = Field(default=1, ge=0, le=5)
    language: str | None = None


class EntityType(DomainModel):
    """A type of thing."""

    id: str
    name: str
    label: dict[str, str]
    definition: str
    not_: str | None = Field(default=None, alias="not")
    examples: list[str] = Field(default_factory=list)
    parent: str | None = None
    abstract: bool = False
    key: str | None = None
    within: str | None = None
    pattern: str | None = None
    attributes: list[Attribute] = Field(default_factory=list)
    status: Status


class RelationType(DomainModel):
    """A type of relation and the pairs of types that it may connect.

    ``document_relation`` says that the relation is also one between the documents with
    the names of its two ends, e.g. ``annex_of`` if its source is an annex of its target.
    """

    id: str
    name: str
    label: dict[str, str]
    pairs: list[tuple[str, str]] = Field(min_length=1)
    definition: str
    attributes: list[Attribute] = Field(default_factory=list)
    # An empty field is not part of the digest, so the digest of an older file stays.
    document_relation: (
        Literal["replaces", "annex_of", "amends", "drops", "references"] | None
    ) = Field(default=None, exclude_if=lambda kind: kind is None)
    status: Status


class Question(DomainModel):
    """A question that the graph must answer, and the ways to its answer."""

    id: str
    text: str
    priority: Literal["must", "should"]
    paths: list[list[str]] = Field(default_factory=list)


def _require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


class Ontology(DomainModel):
    """The checked content of an ontology file."""

    format: Literal["runic-ontology/1", "runewright/1"]
    id: str
    version: str = Field(pattern=r"^[\w.+-]{1,40}$")
    main: str | None = None
    languages: list[str] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    types: list[EntityType] = Field(min_length=1)
    relations: list[RelationType] = Field(default_factory=list)
    metadata: list[MetadataField] = Field(default_factory=list)
    content: ContentRules = Field(default_factory=ContentRules)

    @model_validator(mode="after")
    def _check(self) -> Self:
        _require(_ONTOLOGY_ID.fullmatch(self.id), f"id {self.id!r} is not valid")
        self._check_types()
        self._check_relations()
        self._check_fields()
        self._check_questions()
        return self

    def _check_types(self) -> None:
        names = [t.name for t in self.types]
        doubled = sorted({name for name in names if names.count(name) > 1})
        _require(not doubled, f"types that exist twice: {', '.join(doubled)}")
        _require(
            self.main is None or self.main in names,
            f"the main type {self.main} does not exist",
        )
        for t in self.types:
            _require(_TYPE_NAME.fullmatch(t.name), f"{t.name!r} is no valid type name")
            _require(
                t.name not in _RUNIC_TYPES, f"{t.name} belongs to the content layer"
            )
            _require(
                t.parent is None or t.parent in names,
                f"{t.name}: the parent {t.parent} does not exist",
            )
            _require(
                t.within is None or (t.within in names and t.within != t.name),
                f"{t.name}: the owner {t.within} does not exist",
            )
            _require(
                t.key is None or t.key in {a.name for a in t.attributes},
                f"{t.name}: the key {t.key} is not one of its attributes",
            )
            if t.pattern is not None:
                try:
                    re.compile(t.pattern)
                except re.error as exc:
                    raise ValueError(f"{t.name}: wrong pattern: {exc}") from exc

    def _check_relations(self) -> None:
        known = {t.name for t in self.types}
        names = [r.name for r in self.relations]
        doubled = sorted({name for name in names if names.count(name) > 1})
        _require(not doubled, f"relations that exist twice: {', '.join(doubled)}")
        for r in self.relations:
            _require(
                _RELATION_NAME.fullmatch(r.name),
                f"{r.name!r} is no valid relation name",
            )
            _require(
                r.name not in _RUNIC_RELATIONS, f"{r.name} belongs to the content layer"
            )
            unknown = sorted({end for pair in r.pairs for end in pair} - known)
            _require(not unknown, f"{r.name}: unknown types {', '.join(unknown)}")

    def _check_fields(self) -> None:
        owners: list[tuple[str, list[Attribute]]] = [
            *((t.name, t.attributes) for t in self.types),
            *((r.name, r.attributes) for r in self.relations),
            ("metadata", list(self.metadata)),
        ]
        for owner, fields in owners:
            for field in fields:
                _require(
                    _FIELD_NAME.fullmatch(field.name) and not iskeyword(field.name),
                    f"{owner}: {field.name!r} is no valid field name",
                )
                _require(
                    field.name not in _RUNIC_FIELDS,
                    f"{owner}: runic sets the field {field.name} itself",
                )
        for field in self.metadata:
            _require(
                field.name not in _VALIDITY or field.type == "date",
                f"metadata: {field.name} needs the type date",
            )

    def _check_questions(self) -> None:
        """Every step of a path must exist, in either direction."""
        pairs = {r.name: r.pairs for r in self.relations}
        labels = {t.name: self.labels_of(t.name) for t in self.types}
        for question in self.questions:
            for path in question.paths:
                ends, steps = path[::2], path[1::2]
                _require(len(ends) == len(steps) + 1, f"{question.id}: incomplete path")
                for (a, b), rel in zip(pairwise(ends), steps, strict=True):
                    sources, targets = labels.get(a, []), labels.get(b, [])
                    _require(
                        any(
                            (x in sources and y in targets)
                            or (y in sources and x in targets)
                            for x, y in pairs.get(rel, [])
                        ),
                        f"{question.id}: there is no {a} {rel} {b}",
                    )

    def usable_types(self) -> list[EntityType]:
        """Return the types that a thing can have."""
        return [t for t in self.types if not t.abstract and t.status != "rejected"]

    def usable_relations(self) -> list[RelationType]:
        """Return the relations that nobody rejected."""
        return [r for r in self.relations if r.status != "rejected"]

    def labels_of(self, type_name: str) -> list[str]:
        """Return all labels of a thing, from the general to the special one."""
        parents = {t.name: t.parent for t in self.types}
        chain: list[str] = []
        current: str | None = type_name
        while current is not None and current not in chain:
            chain.insert(0, current)
            current = parents.get(current)
        return ["Entity", *chain]

    def attributes_of(self, type_name: str) -> list[Attribute]:
        """Return the attributes of a type and of all types above it."""
        by_name = {t.name: t for t in self.types}
        found = {
            a.name: a
            for label in self.labels_of(type_name)[1:]
            for a in by_name[label].attributes
        }
        return list(found.values())

    def main_type(self) -> str:
        """Return the type of the thing that one document describes.

        Without ``main`` it is the type inside which most other types are named.
        """
        owners = [t.within for t in self.usable_types() if t.within]
        most = max(dict.fromkeys(owners), key=owners.count) if owners else ""
        return self.main or most

    def digest(self) -> str:
        """Return a hash of the content. Comments and layout do not change it."""
        return hashlib.sha256(self.model_dump_json(by_alias=True).encode()).hexdigest()

    def card(self) -> str:
        """Return the text about the ontology that the model reads."""
        lines = ["Entity types:"]
        for t in self.usable_types():
            limits = f" {t.not_}" if t.not_ else ""
            example = f" Example: {t.examples[0]}." if t.examples else ""
            lines.append(f"- {t.name}: {t.definition}{limits}{example}")
        lines += [
            "- Other: use this when no type fits.",
            "",
            "Allowed relations (source -> target). Use no others:",
        ]
        for r in self.usable_relations():
            pairs = "; ".join(f"{a} -> {b}" for a, b in r.pairs)
            lines.append(f"- {r.name}: {pairs}. {r.definition}")
        attributes = [
            f"{t.name}.{a.name}" + (f" [{a.unit}]" if a.unit else "")
            for t in self.usable_types()
            for a in self.attributes_of(t.name)
        ]
        if attributes:
            lines += [
                "",
                "These are attributes, never entities: " + ", ".join(attributes),
            ]
        return "\n".join(lines)
