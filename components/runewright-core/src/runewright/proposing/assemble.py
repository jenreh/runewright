"""Score drafts and turn the answers into a checked ontology. Pure code."""

import re
from collections.abc import Iterable
from collections.abc import Set as AbstractSet
from itertools import combinations, pairwise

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
# A number and its unit in a column header, as in scan_cycle_time_40_ms
CONDITION = re.compile(r"(^|_)\d+_?(a|bar|c|cm|h|hz|kg|kw|m|mm|ms|s|v|w)(_|$)")
# A model code such as srk15_20_25, or the counter of a repeated header
CODE = re.compile(r"\d+_\d+|_\d$")
OFTEN = 3  # mentions from which a name counts for the agreement
# Two types that share more of the smaller one's names than this cannot be told apart
SAME_NAMES = 1 / 3

# Without this a reader skips "mount the device", because no word names the mounting,
# or it makes a new thing for each device that is mounted.
WORK = (
    " The text or its section heading often names it only with a verb. Take it then "
    "too. Its name is the noun for the work alone: "
    '"paint the door" gives "painting", not "painting the door".'
)
# Each passage of a document is about one thing, but often only the heading says which
MAIN = (
    " Take it also from a passage where only the section heading names it. What a "
    "passage names usually belongs to the one that the passage or its document is "
    "about. State that relation too, even if the sentence does not repeat the name."
)
# A value named together with its owner is a different thing for each owner
VALUE = (
    ' Its name is the name of the value alone: "the oven weighs 40 kg" gives '
    '"weight", not "weight of the oven". If the text does not say what the value is '
    "called, the value itself is the name."
)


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


def _overlaps(
    names: dict[str, list[str]],
) -> dict[tuple[str, str], tuple[float, list[str]]]:
    """Return the pairs of types that the documents call by the same names."""
    held: dict[str, set[str]] = {}
    for name, chosen in names.items():
        for type_ in set(chosen) - {"Other"}:
            held.setdefault(type_, set()).add(name)
    found = {}
    for a, b in combinations(sorted(held), 2):
        shared = held[a] & held[b]
        share = len(shared) / min(len(held[a]), len(held[b]))
        if len(shared) >= OFTEN and share > SAME_NAMES:
            found[a, b] = share, sorted(shared)
    return found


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
    overlaps = _overlaps(names)
    return Score(
        overlapping={pair: shared for pair, (_, shared) in overlaps.items()},
        overlap=max((share for share, _ in overlaps.values()), default=0.0),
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


def _attributes(details: Details, owner: str, values: bool) -> list[Attribute]:
    """Return the attributes. One for each condition would give a property many names.

    Such columns become one value and the condition under which it holds.
    """
    found = {
        name: Attribute(name=name, type=a.type, unit=a.unit or None)
        for a in details.attributes
        if is_field_name(name := field_name(a.name, owner)) and name != "name"
    }
    conditioned = [name for name in found if CONDITION.search(name)]
    for name in conditioned:
        del found[name]
    if conditioned or values:
        for name in ("value", "condition"):
            found.setdefault(name, Attribute(name=name, type="text"))
    return [a for name, a in found.items() if not CODE.search(name)]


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


def pairs_of(relations: Iterable[RelationType]) -> set[frozenset[str]]:
    """Return the pairs of types that *relations* connect, in either direction."""
    return {frozenset(pair) for r in relations for pair in r.pairs}


def _needed(
    relations: dict[str, RelationType],
    answer: RelationsAnswer,
    main: str | None,
    frequent: AbstractSet[frozenset[str]],
) -> list[RelationType]:
    """Leave out what no path mentions, unless the graph needs it.

    It needs a relation for each type, for each pair with the main type, and for each
    pair that is *frequent* in the documents.
    """
    mentioned = {relation_name(step) for p in answer.paths for step in p.path[1::2]}
    kept = dict(relations)
    for name, relation in relations.items():
        others = pairs_of(r for n, r in kept.items() if n != name)
        only_here = pairs_of([relation]) - others
        related = {t for pair in others for t in pair}
        if (
            name not in mentioned
            and all(pair <= related for pair in only_here)
            and not any(main in pair or pair in frequent for pair in only_here)
        ):
            del kept[name]
    return [
        r.model_copy(update={"id": f"r{number:02}"})
        for number, r in enumerate(kept.values(), 1)
    ]


def _on_parts(
    relations: list[RelationType],
    main: str | None,
    work: AbstractSet[tuple[str, str]],
) -> list[RelationType]:
    """Let work on the main thing also be done on what the documents say it is done on.

    A pair in the other direction, e.g. a part that needs upkeep, says something else.
    """
    known = {pair for r in relations for pair in r.pairs}
    return [
        r.model_copy(
            update={
                "pairs": r.pairs
                + [p for p in sorted(work - known) if (p[0], main) in r.pairs]
            }
        )
        for r in relations
    ]


def build_ontology(
    name: str,
    languages: list[str],
    questions: list[Question],
    *,
    plan: Plan,
    details: dict[str, Details],
    answer: RelationsAnswer,
    within: set[str],
    frequent: AbstractSet[frozenset[str]] = frozenset(),
    work: AbstractSet[tuple[str, str]] = frozenset(),
) -> Ontology:
    """Return the draft. What breaks a rule of the format is left out."""
    planned = {t.name: t for t in usable_types(plan).types}
    main = type_name(answer.main)
    main = main if main in planned else None
    types = []
    for number, (title, t) in enumerate(planned.items(), 1):
        found = details.get(title, Details(key="", attributes=[]))
        attributes = _attributes(found, title, t.holds_values)
        key = found.key if found.key in {a.name for a in attributes} else None
        types.append(
            EntityType.model_validate(
                {
                    "id": f"t{number:02}",
                    "name": title,
                    "label": _labels(t.labels, title),
                    "definition": t.definition
                    + (WORK if found.is_work else "")
                    + (VALUE if t.holds_values else "")
                    + (MAIN if title == main else ""),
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
    needed = _on_parts(_needed(relations, answer, main, frequent), main, work)
    allowed = {r.name: r.pairs for r in needed}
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
        relations=needed,
    )
