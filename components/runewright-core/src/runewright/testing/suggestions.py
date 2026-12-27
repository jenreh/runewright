"""Changes that the results of a test suggest, see section 8 of the concept."""

import re
from collections import Counter, defaultdict
from itertools import combinations

from runewright.ontology import Ontology
from runewright.testing.domain import Reading, Suggestion, TestSet
from runewright.testing.measures import types_by_name, unrelated
from runewright.testing.rules import OTHER_TYPE, plain_name

_CONFUSED_WITH_MANY = 3
_OFTEN_TURNED = 3
_STABLE = 0.90
# A number with a short unit, e.g. "16 bar" or "24 V".
_VALUE = re.compile(r"[<>±~]?\s*\d+([.,]\d+)?\s*(%|°\s?C|[A-Za-zµ]{1,4}(/\w{1,3})?)")


def _confusions(readings: list[Reading]) -> list[Suggestion]:
    pairs: Counter = Counter()
    for counts in types_by_name(readings).values():
        pairs.update(combinations(sorted(set(counts) - {OTHER_TYPE}), 2))
    others: dict[str, set[str]] = defaultdict(set)
    for a, b in pairs:
        others[a].add(b)
        others[b].add(a)
    vague = {t for t, found in others.items() if len(found) >= _CONFUSED_WITH_MANY}
    return [
        Suggestion(
            code="merge_types",
            message=f"{a} and {b} are confused for {n} names: merge them, "
            "or make one the parent of the other",
        )
        for (a, b), n in pairs.most_common()
        if not {a, b} & vague
    ] + [
        Suggestion(
            code="rewrite_definition",
            message=f"{t} is confused with many types: rewrite its definition",
        )
        for t in sorted(vague)
    ]


def _listed(names: list[str]) -> str:
    return ", ".join(sorted(names)[:5])


def suggest(
    ontology: Ontology, readings: list[Reading], testset: TestSet
) -> list[Suggestion]:
    """Return what the team should look at, from the readings of a test."""
    found = _confusions(readings)
    things = [(r, t) for r in readings for t in r.things]

    others = {plain_name(t.name) for _, t in things if t.type == OTHER_TYPE}
    if len(others) > 1:
        found.append(
            Suggestion(
                code="add_type",
                message=f"{len(others)} things fit no type: add a type for "
                f"{_listed(list(others))}",
            )
        )

    lost: dict[tuple[str, str], int] = Counter(
        (v.type, v.attribute) for r in readings for v in r.lost_values
    )
    found += [
        Suggestion(
            code="add_attribute",
            message=f"{n} values of {type_}.{name} are lost: add the attribute",
        )
        for (type_, name), n in sorted(lost.items())
    ]

    values = {t.name for _, t in things if _VALUE.fullmatch(t.name.strip())}
    if values:
        found.append(
            Suggestion(
                code="value_as_thing",
                message=f"values appear as things, e.g. {_listed(list(values))}: "
                "add an attribute",
            )
        )

    total = Counter(
        type_
        for type_, _ in {(t.type, (r.document, plain_name(t.name))) for r, t in things}
    )
    free = Counter(
        type_
        for type_, _ in {(type_, key[1:]) for key, type_ in unrelated(readings).items()}
    )
    found += [
        Suggestion(
            code="no_relation",
            message=f"{free[t]} of {total[t]} things of type {t} have no relation: "
            "add a relation, or drop the type",
        )
        for t in sorted(free)
        if total[t] > 1 and free[t] > total[t] / 2
    ]

    links = [rel for r in readings for rel in r.relations]
    for name in (r.name for r in ontology.usable_relations()):
        mine = [rel for rel in links if rel.rel_type == name]
        turned = sum(rel.turned for rel in mine)
        if turned >= _OFTEN_TURNED and turned >= len(mine) / 2:
            found.append(
                Suggestion(
                    code="rename_relation",
                    message=f"{name} often has the wrong direction: rename it so "
                    "that the direction is clear",
                )
            )

    runs = {r.run for r in readings}
    seen: dict[tuple[str, str], set[int]] = defaultdict(set)
    for r, t in things:
        seen[(r.record, plain_name(t.name))].add(r.run)
    stable = sum(len(s) == len(runs) for s in seen.values())
    if len(runs) > 1 and seen and stable / len(seen) < _STABLE:
        found.append(
            Suggestion(
                code="read_twice",
                message=f"{len(seen) - stable} of {len(seen)} things are found in "
                "only some runs: read each passage twice and join the results",
            )
        )
    return found
