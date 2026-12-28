"""Corrections by hand, as in section 7 of the concept. Pure code.

The entries follow runic (``runic/rag/corrections.py``), which applies them to a
graph. runic ignores ``date``, ``by``, ``kind`` and ``reason``.
"""

import re
from datetime import date as Date  # noqa: N812 - a field of the entry is named date
from typing import Literal

from pydantic import Field

from runewright.base import DomainModel
from runewright.evidence import Evidence
from runewright.ontology import Ontology

type Action = Literal[
    "add", "change", "remove", "confirm", "merge", "keep_apart", "withdraw"
]

AROUND = 40  # characters before and after a quote
_RELATION = re.compile(r"(.+?) -([A-Z0-9_]+)-> (.+)")


class CorrectionError(Exception):
    """A correction breaks a rule, or the file cannot be used."""


class Place(DomainModel):
    """Where a fact stands. The words around the quote tell equal quotes apart."""

    document: str
    quote: str = Field(min_length=1)
    page: int | None = None
    record: str = ""
    before: str = ""
    after: str = ""


class ThingRef(DomainModel):
    """A thing by the id of its type, its name and the name of its owner."""

    type: str
    name: str = Field(min_length=1)
    within: str = ""
    attributes: dict[str, str] = Field(default_factory=dict)
    source: Place | None = None

    @property
    def key(self) -> tuple[str, str, str]:
        return self.type, self.name, self.within


class RelationRef(DomainModel):
    """A relation by its id and its two ends."""

    relation: str
    start: ThingRef = Field(alias="from")
    end: ThingRef = Field(alias="to")
    attributes: dict[str, str] = Field(default_factory=dict)

    @property
    def key(self) -> tuple:
        return self.relation, self.start.key, self.end.key


type Fact = ThingRef | RelationRef


class Correction(DomainModel):
    """One line of ``corrections.jsonl``. Nobody edits or deletes a line."""

    id: str = Field(min_length=1)
    date: Date
    by: str = Field(min_length=1)
    action: Action
    kind: Literal["thing", "relation"] | None = None
    old: Fact | list[ThingRef] | None = None
    new: Fact | None = None
    source: Place | None = None
    reason: str = ""
    withdraws: str | None = None

    def facts(self) -> list[Fact]:
        old = self.old if isinstance(self.old, list) else [self.old]
        return [f for f in [*old, self.new] if f is not None]

    def line(self) -> str:
        return self.model_dump_json(by_alias=True, exclude_defaults=True)


def active(entries: list[Correction]) -> list[Correction]:
    """Return the entries that nobody withdrew, without the withdrawals."""
    withdrawn: set[str] = set()
    found: list[Correction] = []
    # From the end, because a withdrawal can be withdrawn too.
    for entry in reversed(entries):
        if entry.id in withdrawn:
            continue
        if entry.action == "withdraw":
            withdrawn.add(entry.withdraws or "")
        else:
            found.append(entry)
    return found[::-1]


def parse_fact(text: str, ontology: Ontology) -> Fact:
    """Read ``Type:name @ owner`` or ``fact -RELATION-> fact``."""
    if not (found := _RELATION.fullmatch(text)):
        return _thing(text, ontology)
    start, name, end = _thing(found[1], ontology), found[2], _thing(found[3], ontology)
    relation = next((r for r in ontology.relations if r.name == name), None)
    if relation is None:
        raise CorrectionError(f"there is no relation {name}")
    names = {t.id: t.name for t in ontology.types}
    pair = (names[start.type], names[end.type])
    if pair not in relation.pairs:
        raise CorrectionError(
            f"the ontology does not allow {pair[0]} {name} {pair[1]}: add this pair "
            "to the relation first"
        )
    return RelationRef.model_validate(
        {"relation": relation.id, "from": start, "to": end}
    )


def _thing(text: str, ontology: Ontology) -> ThingRef:
    kind, colon, rest = text.partition(":")
    name, _, within = rest.partition(" @ ")
    if not colon or not name.strip():
        raise CorrectionError(f"{text!r} is not written as Type:name")
    found = next((t for t in ontology.types if t.name == kind.strip()), None)
    if found is None:
        raise CorrectionError(f"there is no type {kind.strip()}")
    return ThingRef(type=found.id, name=name.strip(), within=within.strip())


def _with_values(
    fact: Fact, values: dict[str, str], ontology: Ontology
) -> ThingRef | RelationRef:
    if not values:
        return fact
    if isinstance(fact, ThingRef):
        item = next(t for t in ontology.types if t.id == fact.type)
    else:
        item = next(r for r in ontology.relations if r.id == fact.relation)
    unknown = sorted(set(values) - {a.name for a in item.attributes})
    if unknown:
        raise CorrectionError(f"{item.name} has no attribute {', '.join(unknown)}")
    return fact.model_copy(update={"attributes": values})


def _check_earlier(
    entries: list[Correction], action: Action, facts: list[Fact], *, again: bool
) -> None:
    keys = {f.key for f in facts}
    same = [e for e in active(entries) if keys & {f.key for f in e.facts()}]
    for entry in same:
        apart = action == "merge" and entry.action == "keep_apart"
        if apart and keys == {f.key for f in entry.facts()}:
            raise CorrectionError(
                f"these things are kept apart: withdraw {entry.id} first"
            )
    if same and not again:
        shown = "\n".join(e.line() for e in same)
        raise CorrectionError(
            f"this fact has a correction already, repeat with --again:\n{shown}"
        )


def new_entry(
    log: list[Correction],
    ontology: Ontology | None,
    action: Action,
    facts: list[Fact],
    *,
    day: Date,
    by: str,
    values: dict[str, str] | None = None,
    source: Place | None = None,
    reason: str = "",
    withdraws: str | None = None,
    again: bool = False,
) -> Correction:
    """Return the next entry of *log*.

    *facts* holds one fact, or the old and the new one for ``change``, or the two
    things of ``merge`` and ``keep_apart``. With ``merge`` the first thing stays.
    """
    number = len(log) + 1
    taken = {e.id for e in log}
    while (entry_id := f"c{number:04d}") in taken:
        number += 1
    entry = Correction(id=entry_id, date=day, by=by, action=action, reason=reason)
    if action == "withdraw":
        if withdraws not in {e.id for e in log if _stands(log, e)}:
            raise CorrectionError(f"there is no active entry {withdraws}")
        return entry.model_copy(update={"withdraws": withdraws})

    if ontology is None:
        raise CorrectionError(f"{action} needs the ontology")
    two = action in ("merge", "keep_apart")
    if two:
        things = [f for f in facts if isinstance(f, ThingRef)]
        if len(things) != 2 or things[0].key == things[1].key:
            raise CorrectionError(f"{action} needs two different things")
        old, new = things, things[0] if action == "merge" else None
    else:
        old = None if action in ("add", "confirm") else facts[0]
        new = (
            None
            if action == "remove"
            else _with_values(facts[-1], values or {}, ontology)
        )
        if old is not None and new is not None and type(old) is not type(new):
            raise CorrectionError("change needs two facts of the same kind")
    _check_earlier(log, action, facts, again=again)
    kind = "thing" if isinstance(facts[0], ThingRef) else "relation"
    found = {"kind": kind, "old": old, "new": new, "source": source}
    return entry.model_copy(update=found)


def _stands(log: list[Correction], entry: Correction) -> bool:
    """Return whether nobody withdrew *entry*, which may be a withdrawal."""
    return not any(
        e.action == "withdraw" and e.withdraws == entry.id and _stands(log, e)
        for e in log
    )


def find_place(
    records: list[Evidence],
    quote: str,
    *,
    document: str | None = None,
    page: int | None = None,
) -> Place:
    """Return where *quote* stands in the first document that has it."""
    wanted = " ".join(quote.split())
    hits = [
        (r, text)
        for r in records
        if document in (None, r.document_id) and page in (None, r.page)
        if wanted and wanted in (text := " ".join(r.text.split()))
    ]
    if not hits:
        raise CorrectionError(f"no record has the quote {quote!r}")
    documents = sorted({r.document_id for r, _ in hits})
    if len(documents) > 1:
        raise CorrectionError(
            f"choose with --document, the quote stands in: {', '.join(documents)}"
        )
    record, text = hits[0]
    at = text.index(wanted)
    return Place(
        document=record.document_id,
        quote=wanted,
        page=record.page,
        record=record.id,
        before=text[max(0, at - AROUND) : at],
        after=text[at + len(wanted) : at + len(wanted) + AROUND],
    )
