"""Compare two versions of an ontology by the ids of their items."""

from collections.abc import Sequence
from typing import Literal

from runewright.base import DomainModel
from runewright.ontology.domain import EntityType, Ontology, RelationType

# Fields that the model reads, so a change of them changes what it extracts.
_READ_BY_MODEL = frozenset(
    [
        "definition",
        "not_",
        "examples",
        "parent",
        "abstract",
        "attributes",
        "pairs",
        "status",
    ]
)


class Change(DomainModel):
    action: Literal["added", "removed", "renamed", "changed"]
    kind: Literal["type", "relation"]
    name: str
    old_name: str | None = None
    fields: tuple[str, ...] = ()
    needs_reading: bool = False


def _compare(
    kind: Literal["type", "relation"],
    old: Sequence[EntityType | RelationType],
    new: Sequence[EntityType | RelationType],
    renamed_types: dict[str, str],
) -> list[Change]:
    before = {item.id: item for item in old}
    after = {item.id: item for item in new}
    changes: list[Change] = []
    for item in new:
        earlier = before.get(item.id)
        if earlier is None:
            changes.append(
                Change(action="added", kind=kind, name=item.name, needs_reading=True)
            )
            continue
        if earlier.name != item.name:
            changes.append(
                Change(
                    action="renamed", kind=kind, name=item.name, old_name=earlier.name
                )
            )
        # A type that was only renamed also appears in pairs, parents and so on.
        previous = _with_new_names(earlier, renamed_types)
        fields = tuple(
            field
            for field in type(item).model_fields
            if field != "name" and getattr(previous, field) != getattr(item, field)
        )
        if fields:
            changes.append(
                Change(
                    action="changed",
                    kind=kind,
                    name=item.name,
                    fields=fields,
                    needs_reading=not _READ_BY_MODEL.isdisjoint(fields),
                )
            )
    changes += [
        Change(action="removed", kind=kind, name=item.name)
        for item in old
        if item.id not in after
    ]
    return changes


def _with_new_names(
    item: EntityType | RelationType, renamed: dict[str, str]
) -> EntityType | RelationType:
    if isinstance(item, RelationType):
        pairs = [(renamed.get(a, a), renamed.get(b, b)) for a, b in item.pairs]
        return item.model_copy(update={"pairs": pairs})
    return item.model_copy(
        update={
            "parent": renamed.get(item.parent, item.parent) if item.parent else None,
            "within": renamed.get(item.within, item.within) if item.within else None,
        }
    )


def diff_ontologies(old: Ontology, new: Ontology) -> list[Change]:
    """Return the changes of types and relations from *old* to *new*."""
    names = {t.id: t.name for t in new.types}
    renamed = {t.name: names[t.id] for t in old.types if t.id in names}
    return [
        *_compare("type", old.types, new.types, renamed),
        *_compare("relation", old.relations, new.relations, renamed),
    ]
