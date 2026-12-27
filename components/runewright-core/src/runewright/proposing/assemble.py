"""Score drafts and turn the answers into a checked ontology. Pure code."""

import re
from itertools import pairwise

from runewright.ontology import (
    Attribute,
    EntityType,
    Ontology,
    Question,
    RelationType,
    is_field_name,
    is_relation_name,
    is_reserved_field,
    is_type_name,
)
from runewright.proposing.candidates import norm
from runewright.proposing.domain import (
    Details,
    Label,
    Named,
    Plan,
    RelationsAnswer,
    Score,
)

NOT_THINGS = frozenset({"Value", "NotNeeded"})
# Answers for a candidate that fits no type, so no type can have these names.
NOT_TYPES = NOT_THINGS | {"Other"}
OFTEN = 3  # mentions from which a name counts for the agreement


def type_name(text: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", text)
    return "".join(w[0].upper() + w[1:] for w in words)


def usable_types(plan: Plan) -> Plan:
    """Return the plan with valid type names. Other types are left out."""
    named = [t.model_copy(update={"name": type_name(t.name)}) for t in plan.types]
    return Plan(
        types=[t for t in named if is_type_name(t.name) and t.name not in NOT_TYPES]
    )


def relation_name(text: str) -> str:
    return "_".join(re.findall(r"[A-Za-z0-9]+", text)).upper()


def field_name(text: str, owner: str) -> str:
    """Return a valid name. A name that runic uses itself gets the type in front."""
    name = "_".join(re.findall(r"[a-z0-9]+", text.lower()))
    return f"{owner.lower()}_{name}" if is_reserved_field(name) else name


def draft_score(
    plan: Plan,
    where: dict[str, str],
    things: list[Named],
    questions: list[Question],
) -> Score:
    """Return how well the types of *plan* hold the things of the documents."""
    names: dict[str, list[str]] = {}
    leftovers: dict[str, None] = {}
    total = other = 0
    for kind, name, _ in things:
        chosen = where.get(norm(kind), "Other")
        if chosen in NOT_THINGS:
            continue
        total += 1
        if chosen == "Other":
            other += 1
            leftovers[norm(kind)] = None
        names.setdefault(" ".join(name.lower().split()), []).append(chosen)
    often = [v for v in names.values() if len(v) >= OFTEN]
    mentions = sum(map(len, often))
    agreed = sum(max(map(v.count, v)) for v in often)
    must = {q.id for q in questions if q.priority == "must"}
    covered = {q for t in plan.types for q in t.questions}
    return Score(
        coverage=(total - other) / total if total else 0.0,
        agreement=agreed / mentions if mentions else 1.0,
        must=len(must & covered) / len(must) if must else 1.0,
        leftovers=list(leftovers),
        confused={
            name: sorted(set(v) - {"Other"})
            for name, v in names.items()
            if len(v) >= OFTEN and len(set(v) - {"Other"}) > 1
        },
    )


def _labels(labels: list[Label], name: str) -> dict[str, str]:
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|_", " ", name)
    given = {x.language: x.text for x in labels if x.text}
    return given or {"en": words.capitalize()}


def _attributes(details: Details, owner: str) -> list[Attribute]:
    found = {
        name: Attribute(name=name, type=a.type, unit=a.unit or None)
        for a in details.attributes
        if is_field_name(name := field_name(a.name, owner)) and name != "name"
    }
    return list(found.values())


def _fits(path: list[str], pairs: dict[str, list[tuple[str, str]]]) -> bool:
    ends, steps = path[::2], path[1::2]
    return (
        len(path) >= 3
        and len(ends) == len(steps) + 1
        and all(
            (a, b) in pairs.get(rel, []) or (b, a) in pairs.get(rel, [])
            for (a, b), rel in zip(pairwise(ends), steps, strict=True)
        )
    )


def build_ontology(
    name: str,
    languages: list[str],
    questions: list[Question],
    *,
    plan: Plan,
    details: dict[str, Details],
    answer: RelationsAnswer,
    within: set[str],
) -> Ontology:
    """Return the draft. What breaks a rule of the format is left out."""
    planned = {t.name: t for t in usable_types(plan).types}
    main = type_name(answer.main)
    main = main if main in planned else None
    types = []
    for number, (title, t) in enumerate(planned.items(), 1):
        found = details.get(title, Details(key="", attributes=[]))
        attributes = _attributes(found, title)
        key = found.key if found.key in {a.name for a in attributes} else None
        types.append(
            EntityType.model_validate(
                {
                    "id": f"t{number:02}",
                    "name": title,
                    "label": _labels(t.labels, title),
                    "definition": t.definition,
                    "not": t.confused_with or None,
                    "examples": [t.example] if t.example else [],
                    "key": key,
                    "within": main if title in within and title != main else None,
                    "attributes": attributes,
                    "status": "proposed",
                }
            )
        )
    relations: dict[str, RelationType] = {}
    for r in answer.relations:
        title = relation_name(r.name)
        pairs = [
            pair
            for p in r.pairs
            if (pair := (type_name(p.source), type_name(p.target)))[0] in planned
            and pair[1] in planned
        ]
        if is_relation_name(title) and pairs and title not in relations:
            relations[title] = RelationType(
                id=f"r{len(relations) + 1:02}",
                name=title,
                label=_labels(r.labels, title.lower()),
                pairs=list(dict.fromkeys(pairs)),
                definition=r.definition,
                status="proposed",
            )
    allowed = {r.name: r.pairs for r in relations.values()}
    paths: dict[str, list[list[str]]] = {}
    for p in answer.paths:
        if _fits(p.path, allowed) and p.path not in paths.get(p.question, []):
            paths.setdefault(p.question, []).append(p.path)
    return Ontology(
        format="runewright/1",
        id=name,
        version="0.1.0",
        main=main,
        languages=languages,
        questions=[
            q.model_copy(update={"paths": paths.get(q.id, [])}) for q in questions
        ],
        types=types,
        relations=list(relations.values()),
    )
