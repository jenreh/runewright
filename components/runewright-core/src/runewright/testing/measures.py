"""The measures and limits of section 8 of the concept."""

from collections import Counter, defaultdict
from collections.abc import Iterable

from runewright.ontology import Ontology
from runewright.testing.domain import (
    Measure,
    Passage,
    Reading,
    Report,
    TestSet,
)
from runewright.testing.rules import OTHER_TYPE, plain_name

# Recall and precision may fall by this much between two versions.
MAX_DROP = 0.02
_COMPARED = (
    "recall_things",
    "precision_things",
    "recall_relations",
    "precision_relations",
)


def _share(part: float, whole: float) -> float | None:
    return part / whole if whole else None


def types_by_name(readings: Iterable[Reading]) -> dict[tuple[str, str], Counter]:
    """Return the types that each name of each document got."""
    types: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for reading in readings:
        for thing in reading.things:
            types[(reading.document, plain_name(thing.name))][thing.type] += 1
    return types


def unrelated(readings: Iterable[Reading]) -> dict[tuple, str]:
    """Return the things that no relation reaches, with their types."""
    things: dict[tuple, str] = {}
    ends: set[tuple] = set()
    for r in readings:
        for t in r.things:
            if t.type != OTHER_TYPE:
                things[(r.run, r.document, plain_name(t.name))] = t.type
        for rel in r.relations:
            ends |= {
                (r.run, r.document, plain_name(end)) for end in (rel.source, rel.target)
            }
    return {key: type_ for key, type_ in things.items() if key not in ends}


def _against_marks(
    readings: list[Reading], passages: dict[str, Passage]
) -> list[Measure]:
    hit_marks = marks = right = found = 0
    hit_links = links = right_links = found_links = 0
    shares: list[float] = []
    for reading in readings:
        passage = passages[reading.record]
        names = {
            plain_name(alias): plain_name(m.name)
            for m in passage.things
            for alias in (m.name, *m.aliases)
        }

        def same(name: str, names: dict[str, str] = names) -> str:
            return names.get(plain_name(name), plain_name(name))

        things = {(same(t.name), t.type) for t in reading.things}
        wanted = [{(same(m.name), kind) for kind in m.type} for m in passage.things]
        hits = sum(not things.isdisjoint(w) for w in wanted)
        hit_marks, marks = hit_marks + hits, marks + len(wanted)
        if wanted:
            shares.append(hits / len(wanted))
        right += sum(any(t in w for w in wanted) for t in things)
        found += len(things)
        triples = {
            (same(r.source), r.rel_type, same(r.target)) for r in reading.relations
        }
        expected = {
            (same(r.source), r.relation, same(r.target)) for r in passage.relations
        }
        hit_links, links = hit_links + len(expected & triples), links + len(expected)
        right_links += len(triples & expected)
        found_links += len(triples)
    return [
        Measure(
            code="found_in_passage",
            label="marked things found, per passage",
            value=_share(sum(shares), len(shares)),
            limit=0.90,
        ),
        Measure(
            code="recall_things",
            label="recall of things",
            value=_share(hit_marks, marks),
        ),
        Measure(
            code="precision_things",
            label="precision of things",
            value=_share(right, found),
        ),
        Measure(
            code="recall_relations",
            label="recall of relations",
            value=_share(hit_links, links),
        ),
        Measure(
            code="precision_relations",
            label="precision of relations",
            value=_share(right_links, found_links),
        ),
    ]


def measure(
    ontology: Ontology, readings: list[Reading], testset: TestSet | None = None
) -> list[Measure]:
    """Return the measures of *readings*.

    Without a *testset* nobody has said what is in the passages, so the measures that
    compare with marks are missing.
    """
    types = types_by_name(readings)
    repeated = [c for c in types.values() if sum(c.values()) > 1]
    things = [t for r in readings for t in r.things]
    allowed = sum(len(r.relations) for r in readings)
    refused = sum(len(r.refused) for r in readings)
    named = {
        (r.run, r.document, plain_name(t.name))
        for r in readings
        for t in r.things
        if t.type != OTHER_TYPE
    }
    must = [q for q in ontology.questions if q.priority == "must"]
    return [
        Measure(
            code="same_type",
            label="same name, same type",
            value=_share(
                sum(max(c.values()) for c in repeated),
                sum(sum(c.values()) for c in repeated),
            ),
            limit=0.95,
        ),
        Measure(
            code="split_things",
            label="nodes per thing",
            value=_share(sum(len(c) for c in types.values()), len(types)),
            limit=1.05,
            at_least=False,
        ),
        Measure(
            code="allowed_relations",
            label="allowed relations",
            value=_share(allowed, allowed + refused),
            limit=0.95,
        ),
        Measure(
            code="exact_quotes",
            label="exact quotes",
            value=_share(
                sum(r.exact_quotes for r in readings),
                sum(r.quotes for r in readings),
            ),
            limit=0.98,
        ),
        Measure(
            code="other",
            label="things of type Other",
            value=_share(sum(t.type == OTHER_TYPE for t in things), len(things)),
            limit=0.10,
            at_least=False,
        ),
        Measure(
            code="unrelated_things",
            label="things without a relation",
            value=_share(len(unrelated(readings)), len(named)),
            limit=0.15,
            at_least=False,
        ),
        Measure(
            code="must_paths",
            label='"must" questions with a path',
            value=_share(sum(bool(q.paths) for q in must), len(must)),
            limit=1.0,
        ),
        *(
            _against_marks(readings, {p.record: p for p in testset.passages})
            if testset
            else ()
        ),
    ]


def compare(baseline: Report, report: Report) -> list[str]:
    """Return the measures that fell by more than allowed since *baseline*."""
    before = {m.code: m.value for m in baseline.measures}
    pairs = [(m.code, before.get(m.code), m.value) for m in report.measures]
    return [
        f"{code} fell from {old:.1%} to {new:.1%}"
        for code, old, new in pairs
        if code in _COMPARED
        and old is not None
        and new is not None
        and old - new > MAX_DROP + 1e-9
    ]
