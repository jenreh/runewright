"""What of an answer would be written into the graph.

The rules follow ``runic/rag/extraction/facts.py``, so the measures describe what runs later.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable

from runic.rag.extraction.quotes import SECTION_LABEL, find_quote

from runewright.evidence import Evidence
from runewright.ontology import Ontology
from runewright.testing.domain import (
    Extraction,
    FoundRelation,
    FoundThing,
    LostValue,
    Reading,
    ReadRelation,
    ReadThing,
    RefusedRelation,
    Subject,
)

OTHER_TYPE = "Other"


def plain_name(name: str) -> str:
    """Return *name* without case and signs, so spellings of one name are equal."""
    folded = unicodedata.normalize("NFKC", name).casefold()
    return " ".join(re.sub(r"[\W_]+", " ", folded).split())


def _words(*texts: str) -> set[str]:
    return {word for text in texts for word in plain_name(text).split()}


def _flat(text: str) -> str:
    return re.sub(r"[\W_]+", "", text).casefold()


class _Passage:
    """The working state while one answer is checked."""

    def __init__(self, ontology: Ontology, record: Evidence, subject: Subject) -> None:
        self.ontology = ontology
        self.record = record
        self.subject = subject
        self.words = f"{record.section} {record.text}"
        self.text = _flat(self.words)
        self.types = {t.name for t in ontology.usable_types()}
        self.relations = {r.name: r.pairs for r in ontology.usable_relations()}
        self.main = ontology.main_type()
        names = () if subject.many else (subject.name, *subject.aliases)
        self.same = {plain_name(name) for name in names if plain_name(name)}

    def exact(self, quote: str) -> bool:
        return bool(_flat(quote)) and _flat(quote) in self.text

    def with_its_words[T: (FoundThing, FoundRelation)](
        self, item: T, *claims: str
    ) -> T:
        """Return *item* with an almost exact quote replaced by the text.

        The quote stays as it is if a word that would be replaced is also in the
        *claims*: "chlorite" is not proven by the word "chloride".
        """
        quote = find_quote(item.quote, self.words)
        if quote is None:
            return item
        replaced = _words(item.quote.removeprefix(SECTION_LABEL)) - _words(quote)
        if replaced & _words(*claims):
            return item
        return item.model_copy(update={"quote": quote})

    def full_name(self, name: str, type_name: str) -> str:
        """Return the name of the subject for its other names."""
        is_main = self.main in self.ontology.labels_of(type_name)
        is_subject = is_main and plain_name(name) in self.same
        return self.subject.name if is_subject else name.strip()

    def usable(self, thing: FoundThing) -> bool:
        if not plain_name(thing.name):
            return False
        if thing.type == OTHER_TYPE:
            return self.exact(thing.quote)
        return (
            thing.type in self.types and _flat(thing.quote or thing.name) in self.text
        )

    def by_pattern(self, known: list[ReadThing]) -> list[ReadThing]:
        seen = {(t.type, plain_name(t.name)) for t in known}
        added: dict[tuple[str, str], ReadThing] = {}
        for t in self.ontology.usable_types():
            if not t.pattern:
                continue
            for match in re.finditer(t.pattern, self.record.text):
                key = (t.name, plain_name(match[0]))
                if key[1] and key not in seen:
                    added.setdefault(key, ReadThing(name=match[0], type=t.name))
        return list(added.values())

    def orient(self, source: str, relation: str, target: str) -> bool | None:
        """Return True for an allowed pair, False for a reversed one, else None."""
        pairs = self.relations.get(relation, [])
        sources = self.ontology.labels_of(source)
        targets = self.ontology.labels_of(target)
        if any(a in sources and b in targets for a, b in pairs):
            return True
        if any(a in targets and b in sources for a, b in pairs):
            return False
        return None

    def typed(
        self, relation: FoundRelation, types: dict[str, list[str]]
    ) -> ReadRelation | str:
        """Return the relation in the allowed direction, or why it is refused."""
        if _flat(relation.quote) not in self.text:
            return "quote not in the text"
        source, target = plain_name(relation.source), plain_name(relation.target)
        sources, targets = types.get(source), types.get(target)
        if not sources or not targets:
            return "end not found"
        ways = [
            (way, a, b)
            for a in sources
            for b in targets
            if (way := self.orient(a, relation.rel_type, b)) is not None
        ]
        if not ways:
            return "not allowed"
        # A pair in the written direction is better than a reversed one.
        forward, a, b = max(ways, key=lambda entry: entry[0])
        if source == target and a == b:
            return "thing with itself"
        ends = [
            self.full_name(relation.source, a),
            self.full_name(relation.target, b),
        ]
        first, second = ends if forward else reversed(ends)
        return ReadRelation(
            source=first,
            rel_type=relation.rel_type,
            target=second,
            turned=not forward,
        )


def _once[T](items: Iterable[T], key: Callable[[T], object]) -> list[T]:
    """Return the first item for each key. Joined readings find many things again."""
    first: dict[object, T] = {}
    for item in items:
        first.setdefault(key(item), item)
    return list(first.values())


def _same_ends(relation: ReadRelation | RefusedRelation) -> tuple[str, str, str]:
    source, target = plain_name(relation.source), plain_name(relation.target)
    return source, relation.rel_type, target


def check_extraction(
    ontology: Ontology,
    record: Evidence,
    subject: Subject,
    extraction: Extraction,
    run: int = 0,
) -> Reading:
    """Return what the graph gets from *record*, after the rules of *ontology*."""
    passage = _Passage(ontology, record, subject)
    entities = [
        passage.with_its_words(t, t.name, *t.attributes.values())
        for t in extraction.entities
    ]
    usable = [t for t in entities if passage.usable(t)]
    things = [
        ReadThing(name=passage.full_name(t.name, t.type), type=t.type)
        if t.type != OTHER_TYPE
        else ReadThing(name=t.name.strip(), type=t.type)
        for t in usable
    ]
    things += passage.by_pattern(things)

    types: dict[str, list[str]] = {}
    for found, thing in zip(usable, things, strict=False):
        if thing.type != OTHER_TYPE:
            types.setdefault(plain_name(found.name), []).append(thing.type)
    for thing in things:
        if thing.type != OTHER_TYPE:
            types.setdefault(plain_name(thing.name), []).append(thing.type)
    if passage.main:
        for name in passage.same:
            types.setdefault(name, [passage.main])

    relations = [
        passage.with_its_words(r, r.source, r.target) for r in extraction.relations
    ]
    checked = [(r, passage.typed(r, types)) for r in relations]
    known = {t: {a.name for a in ontology.attributes_of(t)} for t in passage.types}
    lost = [
        LostValue(type=t.type, attribute=name, item=f"{t.name}: {name} = {value}")
        for t in usable
        if t.type != OTHER_TYPE
        for name, value in t.attributes.items()
        if value and name not in known[t.type]
    ]
    # What the model copied, before a quote was replaced
    quotes = [t.quote for t in extraction.entities]
    quotes += [r.quote for r in extraction.relations]
    return Reading(
        record=record.id,
        document=record.document_id,
        run=run,
        things=_once(
            (
                t
                for t in things
                if t.type != OTHER_TYPE or plain_name(t.name) not in types
            ),
            lambda t: (plain_name(t.name), t.type),
        ),
        relations=_once(
            (r for _, r in checked if isinstance(r, ReadRelation)), _same_ends
        ),
        refused=_once(
            (
                RefusedRelation(
                    source=found.source,
                    rel_type=found.rel_type,
                    target=found.target,
                    reason=r,
                )
                for found, r in checked
                if isinstance(r, str)
            ),
            _same_ends,
        ),
        lost_values=_once(lost, lambda v: v.item),
        quotes=len(quotes),
        exact_quotes=sum(passage.exact(q) for q in quotes),
    )
