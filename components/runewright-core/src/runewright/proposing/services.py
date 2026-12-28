"""Propose a draft: read a sample, collect candidates and let code check each step."""

from runewright.evidence import Evidence
from runewright.ontology import Question
from runewright.proposing import prompts
from runewright.proposing.calls import Limited, Model, gather
from runewright.proposing.candidates import (
    Candidates,
    batches,
    keep_quoted,
    norm,
    table_candidates,
)
from runewright.proposing.domain import (
    Follow,
    KnownSubject,
    PassageAnswer,
    Progress,
    Proposal,
    ProposalError,
    Scope,
    SubjectAnswer,
    TableAnswer,
    TableMapping,
)
from runewright.proposing.drafting import Drafting, choose_details, own_names, relate
from runewright.proposing.support import find_support, review

VOTES = 3  # answers to each question about a table or a document
TABLE_KINDS = ("table", "parts_list", "room_label")


async def _nobody_follows(_: Progress) -> None:
    pass


async def _subject(
    model: Limited, document: str, records: list[Evidence]
) -> KnownSubject:
    """Name what a document describes, from its notes and first records."""
    notes = [r.text for r in records if r.kind == "note"]
    first = [r.text for r in records if r.kind != "note"][:3]
    text = "\n\n".join([f"File: {document}", *notes, *first])[:4000]
    answer = await model.ask(prompts.SUBJECT, text, SubjectAnswer)
    if answer is None:
        return KnownSubject(name=document)
    return KnownSubject.model_validate(answer.model_dump())


async def _tells_apart(
    model: Limited, type_: str, subject: KnownSubject, records: list[Evidence]
) -> bool:
    """Return whether a document says different things about several things."""
    heads = list(dict.fromkeys(r.section[:120] for r in records if r.section))
    text = "\n".join(
        [
            f"Type: {type_}",
            f"Document: {subject.name}",
            "\nHeadings:",
            *_spread(heads, 40),
            "\nPassages:",
            *(f"{r.text[:500]}\n" for r in _spread(records, 6)),
        ]
    )
    answers = await gather(
        [model.ask(prompts.SCOPE, text, Scope, run) for run in range(VOTES)]
    )
    given = [a.answer for a in answers if a is not None]
    return given.count("several_different") * 2 > len(given)


def _spread[T](items: list[T], number: int) -> list[T]:
    """Return at most *number* items from all parts of a list."""
    return items[:: max(1, len(items) // number)][:number]


async def _mapping(model: Limited, record: Evidence) -> TableMapping | None:
    """Ask several times and take the most frequent answer."""
    text = f"Section: {record.section}\n{record.text[:3500]}"
    answers = await gather(
        [model.ask(prompts.TABLE, text, TableAnswer, run) for run in range(VOTES)]
    )
    given = [a for a in answers if a is not None]
    if not given:
        return None
    meanings = [(a.layout, norm(a.kind), [c.role for c in a.columns]) for a in given]
    best = max(range(len(given)), key=lambda i: meanings.count(meanings[i]))
    return TableMapping(
        record=record.id, document=record.document_id, **given[best].model_dump()
    )


def _placed(mapping: TableMapping, where: dict[str, str]) -> TableMapping:
    """Note the types that the draft gives a table, unless a person has set them."""
    if mapping.type:
        return mapping
    targets = {
        c.label: where.get(norm(c.target_kind or c.name), "")
        for c in mapping.columns
        if c.role == "reference"
    }
    return mapping.model_copy(
        update={"type": where.get(norm(mapping.kind), ""), "targets": targets}
    )


async def _passages(
    model: Limited,
    records: list[Evidence],
    subjects: dict[str, KnownSubject],
    task: str,
    found: Candidates,
    *,
    most: int | None,
    on_progress: Follow,
) -> float:
    """Read batches until two in a row add no kind that two documents have.

    Return the share of the passages that was read, at *most* so many.
    """
    documents = min(2, len({r.document_id for r in records}) or 1)
    quiet = done = answered = 0
    prose = [r for r in records if r.kind == "prose"]
    chosen = batches(prose, most=most)
    total = sum(map(len, chosen))

    async def read(record: Evidence) -> tuple[Evidence, PassageAnswer | None]:
        nonlocal answered
        subject = subjects[record.document_id]
        text = (
            f"The document describes: {subject.name}\n"
            f"Section: {record.section}\n\n{record.text}"
        )
        answer = await model.ask(task, text, PassageAnswer)
        kept = keep_quoted(answer, record) if answer else None
        answered += 1
        await on_progress(
            Progress(
                stage="passages",
                done=answered,
                total=total,
                record=record.id,
                things=kept.things if kept else [],
                relations=kept.relations if kept else [],
            )
        )
        return record, kept

    await on_progress(Progress(stage="passages", total=total))
    for batch in chosen:
        before = found.common(documents)
        for record, kept in await gather([read(r) for r in batch]):
            if kept is None:
                continue
            kinds = {t.name: t.kind for t in kept.things}
            for thing in kept.things:
                found.things.append((thing.kind, thing.name, record.document_id))
                found.found.append((thing.kind, record.id))
            found.links += [
                (kinds[r.source], r.relation, kinds[r.target], record.id)
                for r in kept.relations
                if r.source in kinds and r.target in kinds
            ]
        quiet = quiet + 1 if found.common(documents) <= before else 0
        done += len(batch)
        if quiet == 2:
            break
    return done / len(prose) if prose else 1


async def propose(
    name: str,
    languages: list[str],
    questions: list[Question],
    records: list[Evidence],
    model: Model,
    *,
    subjects: dict[str, KnownSubject] | None = None,
    tables: dict[str, TableMapping] | None = None,
    passages: int | None = None,
    workers: int = 8,
    on_progress: Follow = _nobody_follows,
) -> Proposal:
    """Return a draft ontology for *records* that answers *questions*.

    At most so many *passages* are read, in turn from all documents. *on_progress*
    hears about each one.
    """
    # The model reads text, and a figure has at most a caption.
    records = [r for r in records if r.kind != "figure"]
    if not questions:
        raise ProposalError("the project needs at least one question")
    if not records:
        raise ProposalError("there are no evidence records")
    limited = Limited(model, workers)
    documents: dict[str, list[Evidence]] = {}
    for record in records:
        documents.setdefault(record.document_id, []).append(record)

    known = {k: v for k, v in (subjects or {}).items() if v.confirmed}
    new = [d for d in documents if d not in known]
    answers = await gather([_subject(limited, d, documents[d]) for d in new])
    named = known | dict(zip(new, answers, strict=True))

    confirmed = {k: v for k, v in (tables or {}).items() if v.confirmed}
    table_records = [r for r in records if r.kind in TABLE_KINDS]
    asked = [r for r in table_records if r.id not in confirmed]
    mapped = await gather([_mapping(limited, r) for r in asked])
    mappings = confirmed | {m.record: m for m in mapped if m is not None}

    found = Candidates()
    for record in table_records:
        if mapping := mappings.get(record.id):
            candidates = table_candidates(record, mapping)
            found.things += candidates.things
            found.fields += candidates.attributes
            found.found += [(kind, record.id) for kind, _, _ in candidates.things]
            found.links += [(s, v, t, record.id) for s, v, t, _ in candidates.links]
    listed = prompts.listed(questions)
    task = prompts.PASSAGE.format(data=prompts.DATA, questions=listed)
    share = await _passages(
        limited, records, named, task, found, most=passages, on_progress=on_progress
    )
    if not found.things:
        raise ProposalError("the model found nothing to draft types from")

    await on_progress(Progress(stage="draft"))
    drafting = Drafting(limited, questions, languages, found.things)
    plan, where = await drafting.best()
    own = await own_names(limited, found, where, documents)
    details = await choose_details(limited, plan, where, found, drafting.asked)
    ontology = await relate(
        limited,
        name,
        languages,
        questions,
        plan=plan,
        where=where,
        details=details,
        own=own,
        found=found,
        share=share,
    )
    if main := next((t for t in plan.types if t.name == ontology.main), None):
        type_ = f"{main.name}: {main.definition}"
        many = await gather(
            [_tells_apart(limited, type_, named[d], documents[d]) for d in new]
        )
        for document, is_many in zip(new, many, strict=True):
            named[document] = named[document].model_copy(update={"many": is_many})
    support = find_support(ontology, where, found)
    mappings = {k: _placed(m, where) for k, m in mappings.items()}
    return Proposal(
        ontology=ontology,
        subjects=named,
        tables=mappings,
        support=support,
        notes=review(ontology, support, {r.id: r.document_id for r in records}),
    )
