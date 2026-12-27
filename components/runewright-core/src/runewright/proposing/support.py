"""Which records show each item, and what a person should look at. Pure code."""

from runewright.ontology import Ontology, find_problems
from runewright.proposing.candidates import Candidates, norm

TOO_FEW_DOCUMENTS = 3


def find_support(
    ontology: Ontology, where: dict[str, str], found: Candidates
) -> dict[str, list[str]]:
    """Return for each type, relation and attribute the records that show it."""
    support: dict[str, set[str]] = {
        item.name: set() for item in [*ontology.types, *ontology.relations]
    }
    for kind, record in found.found:
        if (title := where.get(norm(kind), "")) in support:
            support[title].add(record)
    for t in ontology.types:
        for attribute in t.attributes:
            support[f"{t.name}.{attribute.name}"] = {
                record
                for kind, record in found.found
                if where.get(norm(kind)) == t.name
                and any(
                    f.name == attribute.name and norm(f.kind) == norm(kind)
                    for f in found.fields
                )
            }
    for source, _, target, record in found.links:
        ends = (where.get(norm(source), ""), where.get(norm(target), ""))
        for r in ontology.relations:
            if ends in r.pairs or ends[::-1] in r.pairs:
                support[r.name].add(record)
    return {item: sorted(records) for item, records in support.items()}


def review(
    ontology: Ontology, support: dict[str, list[str]], documents: dict[str, str]
) -> list[str]:
    notes = [f.message for f in find_problems(ontology)]
    used = {x for q in ontology.questions for p in q.paths for x in p[::2]}
    shapes: dict[tuple, str] = {}
    for t in ontology.types:
        supporting = {documents[r] for r in support[t.name]}
        if t.name not in used and len(supporting) < TOO_FEW_DOCUMENTS:
            notes.append(
                f"{t.name}: no question needs it and {len(supporting)} documents "
                "show it, so consider dropping it"
            )
        shape = (
            frozenset(
                (r.name, pair.index(t.name))
                for r in ontology.relations
                for pair in r.pairs
                if t.name in pair
            ),
            frozenset(a.name for a in t.attributes),
        )
        if shape[0] and shape in shapes:
            notes.append(
                f"{shapes[shape]} and {t.name} have the same relations and "
                "attributes, so consider merging them"
            )
        shapes.setdefault(shape, t.name)
    return notes
