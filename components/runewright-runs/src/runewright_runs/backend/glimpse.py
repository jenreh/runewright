"""The sentence that the page shows while a run reads."""

import re
from collections.abc import Iterable, Sequence
from typing import Final

from runewright.evidence import Evidence
from runewright.ontology import Ontology
from runewright.proposing import Progress
from runewright.testing import Reading

from runewright_runs.backend.models import Glimpse, Source, Word

_LONGEST: Final = 220
"""A longer sentence does not fit into the card."""

_OTHER: Final = "Other"
_SENTENCES: Final = re.compile(r"(?<=[.!?])\s+|\s*\n\s*")

type Names = dict[str, str]
"""The type of each name."""


def of_reading(
    source: Source, record: Evidence, reading: Reading | None, ontology: Ontology
) -> Glimpse:
    """Show a passage that was read with an ontology."""
    if reading is None:
        return _show(source, record, {})
    names = {t.name: t.type for t in reading.things if t.type != _OTHER}
    labels = {r.name: r.label.get("en", r.name) for r in ontology.relations}

    def line(one: str, relation: str, other: str) -> str:
        label = labels.get(relation, _plain(relation))
        return f"{names.get(one, one)} {label} {names.get(other, other)}"

    if reading.relations:
        found = reading.relations[0]
        relation, refused = line(found.source, found.rel_type, found.target), ""
    elif reading.refused:
        left_out = reading.refused[0]
        relation = line(left_out.source, left_out.rel_type, left_out.target)
        refused = left_out.reason
    else:
        relation = refused = ""
    return _show(source, record, names, relation=relation, refused=refused)


def of_progress(source: Source, record: Evidence, step: Progress) -> Glimpse:
    """Show a passage in which the model looked for types."""
    names = {t.name: t.kind for t in step.things}
    relation = ""
    if step.relations:
        found = step.relations[0]
        ends = (names.get(end, end) for end in (found.source, found.target))
        relation = f" {_plain(found.relation)} ".join(ends)
    return _show(source, record, names, relation=relation)


def _show(
    source: Source,
    record: Evidence,
    names: Names,
    *,
    relation: str = "",
    refused: str = "",
) -> Glimpse:
    return Glimpse(
        document=source.subject or source.name,
        document_id=source.id,
        page=record.page,
        language=source.language,
        words=words(record.text, names),
        relation=relation,
        refused=refused,
    )


def _plain(relation: str) -> str:
    return relation.replace("_", " ").lower()


def words(text: str, names: Names) -> list[Word]:
    """Return the sentence with most of the *names*, cut at each of them."""
    sentences = [each for each in _SENTENCES.split(text.strip()) if each]
    if not sentences:
        return []
    # A long name is looked for first, so "pump P-1" is not cut at "P-1".
    longest_first = sorted(filter(str.strip, names), key=len, reverse=True)
    # Each name has a group of its own, because a match can be written differently.
    pattern = "|".join(rf"(?<!\w)({re.escape(name)})(?!\w)" for name in longest_first)
    if not pattern:
        return [Word(text=_shorten(sentences[0]))]
    find = re.compile(pattern, re.IGNORECASE)
    best = max(sentences, key=lambda s: len({m.lastindex for m in find.finditer(s)}))
    types = [names[name] for name in longest_first]
    return list(_cut(best, find, types))


def _cut(sentence: str, find: re.Pattern[str], types: Sequence[str]) -> Iterable[Word]:
    """Cut a sentence. *types* has the type for each group of *find*."""
    first = find.search(sentence)
    start = _start(sentence, first.start() if first else 0)
    end = start + _LONGEST
    if start:
        yield Word(text="… ")
    at = start
    for match in find.finditer(sentence, start):
        if match.end() > end:
            break
        if match.start() > at:
            yield Word(text=sentence[at : match.start()])
        yield Word(text=match[0], type=types[(match.lastindex or 1) - 1])
        at = match.end()
    if rest := _shorten(sentence[at:], end - at):
        yield Word(text=rest)


def _start(sentence: str, first: int) -> int:
    """Return where to begin, so that the *first* name can be seen."""
    if len(sentence) <= _LONGEST or first < _LONGEST // 2:
        return 0
    return sentence.rfind(" ", 0, first - _LONGEST // 4) + 1


def _shorten(text: str, longest: int = _LONGEST) -> str:
    if len(text) <= longest:
        return text
    return f"{text[:longest].rpartition(' ')[0]} …"
