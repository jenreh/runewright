"""Draft types, attributes and relations, and let code check each answer."""

import re
from collections import Counter
from collections.abc import Set as AbstractSet
from types import GenericAlias
from typing import Any, Literal, NamedTuple

from pydantic import ValidationError, create_model

from runewright.evidence import Evidence
from runewright.ontology import Ontology, Question, find_problems
from runewright.ontology.findings import MAX_TYPES
from runewright.proposing import prompts
from runewright.proposing.assemble import (
    NOT_TYPES,
    build_ontology,
    draft_score,
    field_name,
    pairs_of,
    usable_types,
)
from runewright.proposing.calls import Limited, gather
from runewright.proposing.candidates import Candidates, group_kinds, norm
from runewright.proposing.domain import (
    Assigned,
    Assignment,
    AttributePlan,
    Details,
    FieldFound,
    Identity,
    Kind,
    Named,
    PathPlan,
    Plan,
    ProposalError,
    RelationsAnswer,
    Score,
)

DRAFTS = 4
REPAIRS = 3
ATTEMPTS = 4  # to get relations that pass the check
# A pair of types that the documents relate this often needs a relation
FREQUENT = 0.03  # share of all relations in the documents
FREQUENT_FOR_TYPE = 0.2  # or share of the relations of one of the two types
SEEN = 10  # and at least this many
SEEN_AT_LEAST = 3  # also if only a small part of the passages was read
SHOWN_KINDS = 150
KINDS_AT_ONCE = 40


def _line(kind: str, found: Kind) -> str:
    return (
        f"{kind} | {len(found.documents)} documents | {found.mentions} mentions"
        f" | {', '.join(found.examples)}"
    )


def _types(plan: Plan) -> str:
    return "\n".join(
        f"- {t.name}: {t.definition} {t.confused_with}".rstrip() for t in plan.types
    )


class Weakness(NamedTuple):
    """What is wrong with a draft. One error is worse than any number of gaps."""

    errors: int
    gaps: int


def _gaps(ontology: Ontology, frequent: dict[frozenset[str], list[str]]) -> list[str]:
    """Return missing pairs, and relations whose name does not say one thing."""
    known = pairs_of(ontology.relations)
    main = ontology.main
    apart = [
        t.name
        for t in ontology.types
        if main and t.name != main and frozenset((t.name, main)) not in known
    ]
    joined = [
        f"{r.name}: the name joins two verbs. Name the one that matters for the "
        "questions, or make two relations"
        for r in ontology.relations
        if re.search("_(AND|OR)_", r.name)
    ]
    return [
        *joined,
        *(f"{t}: no relation connects it directly with {main}" for t in apart),
    ] + [
        f"{' and '.join(sorted(pair))}: often related in the documents "
        f"({', '.join(verbs[:6])}), but no relation has this pair. "
        "Add it to a relation that you have, if one fits"
        for pair, verbs in frequent.items()
        if pair not in known
    ]


def seen_often(share: float) -> float:
    """Return how many mentions count as often after *share* of the passages."""
    return max(SEEN_AT_LEAST, SEEN * share)


def usual_work(
    pairs: dict[tuple[str, str], list[str]],
    works: AbstractSet[str],
    share: float = 1,
) -> set[tuple[str, str]]:
    """Return on what the documents often say that the work of a type is done."""
    of_work = {w: [p for p in pairs if p[0] == w] for w in works}
    return {
        pair
        for own in of_work.values()
        for pair in own
        if len(pairs[pair])
        >= max(seen_often(share), FREQUENT_FOR_TYPE * sum(len(pairs[p]) for p in own))
    }


def frequent_pairs(
    pairs: dict[tuple[str, str], list[str]], share: float = 1
) -> dict[frozenset[str], list[str]]:
    """Return the pairs that the documents relate often, with the different verbs.

    A pair of a rare type counts too if it holds many of the relations of that type.
    """
    both_ways: dict[frozenset[str], list[str]] = {}
    of_type: Counter[str] = Counter()
    for pair, verbs in pairs.items():
        both_ways.setdefault(frozenset(pair), []).extend(verbs)
        of_type.update(dict.fromkeys(set(pair), len(verbs)))
    total = sum(map(len, pairs.values()))
    return {
        pair: list(dict.fromkeys(verbs))
        for pair, verbs in both_ways.items()
        if len(verbs) >= FREQUENT * total
        or len(verbs)
        >= max(seen_often(share), FREQUENT_FOR_TYPE * min(of_type[t] for t in pair))
    }


class Drafting:
    """Draft types several times, score each draft and repair the best."""

    def __init__(
        self,
        model: Limited,
        questions: list[Question],
        languages: list[str],
        things: list[Named],
    ) -> None:
        self.model = model
        self.questions = questions
        self.things = things
        self.kinds = group_kinds(things)
        self.order = sorted(
            self.kinds,
            key=lambda k: (-len(self.kinds[k].documents), -self.kinds[k].mentions, k),
        )
        self.task = prompts.PLAN.format(languages=", ".join(languages))
        self.asked = f"Questions:\n{prompts.listed(questions)}"

    async def _assign(self, plan: Plan) -> dict[str, str]:
        names = (*(t.name for t in plan.types), *sorted(NOT_TYPES))
        # The choice is closed: the schema holds the names of the types.
        one_of: Any = Literal.__getitem__(names)
        chosen: Any = create_model("Assigned", __base__=Assigned, type=(one_of, ...))
        listed: Any = GenericAlias(list, chosen)
        output = create_model("Assignment", __base__=Assignment, answers=(listed, ...))
        task = prompts.ASSIGN.format(types=_types(plan)) + f"\n\n{self.asked}"
        answers = await gather(
            [
                self.model.ask(
                    task,
                    "\n".join(_line(k, self.kinds[k]) for k in part),
                    output,
                )
                for part in (
                    self.order[i : i + KINDS_AT_ONCE]
                    for i in range(0, len(self.order), KINDS_AT_ONCE)
                )
            ]
        )
        return {
            norm(x.kind.split("|")[0]): x.type
            for a in answers
            if a is not None
            for x in a.answers
        }

    async def _drafts(
        self, task: str, text: str, count: int
    ) -> list[tuple[Score, Plan, dict[str, str]]]:
        plans = await gather(
            [self.model.ask(task, text, Plan, run) for run in range(count)]
        )
        drafts = []
        for plan in plans:
            if plan is None or not (named := usable_types(plan)).types:
                continue
            where = await self._assign(named)
            score = draft_score(named, where, self.things, self.questions)
            drafts.append((score, named, where))
        return drafts

    async def best(self) -> tuple[Plan, dict[str, str]]:
        shown = "\n".join(_line(k, self.kinds[k]) for k in self.order[:SHOWN_KINDS])
        text = f"{self.asked}\n\nCandidate kinds:\n{shown}"
        drafts = await self._drafts(self.task, text, DRAFTS)
        if not drafts:
            raise ProposalError("the model gave no valid draft of types")
        score, plan, where = max(drafts, key=lambda d: d[0].value)
        for _ in range(REPAIRS):
            if not (score.leftovers or score.confused or score.overlapping) and (
                score.must == 1
            ):
                break
            problems = "\n".join(
                [
                    "Leftovers that fit no type:",
                    *(_line(k, self.kinds[k]) for k in score.leftovers[:30]),
                    "Names that got several types:",
                    *(f"{n}: {', '.join(t)}" for n, t in score.confused.items()),
                ]
            )
            if score.overlapping:
                problems += "\n" + "\n".join(
                    [
                        prompts.OVERLAPPING,
                        *(
                            f"{a} and {b}: {', '.join(shared[:10])}"
                            for (a, b), shared in score.overlapping.items()
                        ),
                    ]
                )
            fixed = await self._drafts(
                self.task + prompts.REPAIR,
                f"{self.asked}\n\nDraft:\n{_types(plan)}\n\n{problems}",
                2,
            )
            better = [
                d
                for d in fixed
                if d[0].value > score.value and len(d[1].types) <= MAX_TYPES
            ]
            if not better:
                break
            score, plan, where = max(better, key=lambda d: d[0].value)
        return plan, where


def _passage(name: str, records: list[Evidence]) -> str:
    """Return the text around *name* in the first record that holds it."""
    for record in records:
        rows = [" | ".join(r) for r in record.data.get("rows", [])]
        for text in [record.text, *rows]:
            text = " ".join(text.split())
            if (at := text.lower().find(name.lower())) >= 0:
                return text[max(0, at - 150) : at + len(name) + 150]
    return ""


async def own_names(
    model: Limited,
    found: Candidates,
    where: dict[str, str],
    records: dict[str, list[Evidence]],
) -> set[str]:
    """Return the types whose names are only unique inside another thing."""
    said: dict[tuple[str, str], dict[str, None]] = {}
    for kind, name, document in found.things:
        said.setdefault((where.get(norm(kind), "Other"), name), {})[document] = None
    shared: dict[str, list[tuple[str, list[str]]]] = {}
    for (title, name), documents in said.items():
        if len(documents) > 1 and title not in NOT_TYPES:
            shared.setdefault(title, []).append((name, list(documents)[:2]))

    async def ask(title: str, name: str, documents: list[str]) -> tuple[str, bool]:
        passages = "\n".join(
            f"Passage {i}: {_passage(name, records[d])}"
            for i, d in enumerate(documents, 1)
        )
        answer = await model.ask(
            prompts.IDENTITY, f"Type {title}\nName: {name}\n{passages}", Identity
        )
        return title, answer is not None and answer.answer == "each_has_its_own"

    votes = await gather(
        [ask(t, *item) for t, items in shared.items() for item in items[:5]]
    )
    own = [t for t, is_own in votes if is_own]
    same = [t for t, is_own in votes if not is_own]
    return {t for t in own if own.count(t) > same.count(t)}


def _checked_type(attribute: AttributePlan, columns: list[FieldFound]) -> AttributePlan:
    """Return a number as text if the values in the tables are words."""
    if attribute.type == "number" and all(c.only_words for c in columns):
        return attribute.model_copy(update={"type": "text", "unit": ""})
    return attribute


async def choose_details(
    model: Limited, plan: Plan, where: dict[str, str], found: Candidates, asked: str
) -> dict[str, Details]:
    async def ask(title: str) -> tuple[str, Details | None]:
        fields = [f for f in found.fields if where.get(norm(f.kind)) == title]
        columns = dict.fromkeys(
            f"{f.name} ({f.type}{', ' + f.unit if f.unit else ''})" for f in fields
        )
        text = (
            f"{asked}\n\nAll types:\n{_types(plan)}\n\nChoose for the type {title}.\n"
            f"Candidate columns: {'; '.join(list(columns)[:40]) or 'none'}"
        )
        answer = await model.ask(prompts.DETAILS, text, Details)
        if answer is None:
            return title, None
        known: dict[str, list[FieldFound]] = {}
        for f in fields:
            known.setdefault(field_name(f.name, title), []).append(f)
        attributes = [
            _checked_type(a, known[name])
            for a in answer.attributes
            if (name := field_name(a.name, title)) in known
        ]
        return title, answer.model_copy(update={"attributes": attributes})

    answers = await gather([ask(t.name) for t in plan.types])
    return {title: details for title, details in answers if details is not None}


async def relate(
    model: Limited,
    name: str,
    languages: list[str],
    questions: list[Question],
    *,
    plan: Plan,
    where: dict[str, str],
    details: dict[str, Details],
    own: set[str],
    found: Candidates,
    share: float,
) -> Ontology:
    """Ask for relations and paths until the structure check passes.

    The candidates were *found* in this *share* of the passages.
    """
    pairs: dict[tuple[str, str], list[str]] = {}
    for source, verb, target, _ in found.links:
        a, b = where.get(norm(source), "Other"), where.get(norm(target), "Other")
        if not {a, b} & NOT_TYPES:
            pairs.setdefault((a, b), []).append(verb)
    frequent = frequent_pairs(pairs, share)
    work = usual_work(pairs, {t for t, d in details.items() if d.is_work}, share)
    seen = "\n".join(
        f"{a} -> {b} | {len(v)} times | {', '.join(list(dict.fromkeys(v))[:6])}"
        for (a, b), v in sorted(pairs.items(), key=lambda p: -len(p[1]))[:60]
    )
    base = (
        f"Questions:\n{prompts.listed(questions)}\n\nEntity types:\n{_types(plan)}"
        f"\n\nPairs in the documents:\n{seen}"
    )
    task = prompts.RELATIONS.format(languages=", ".join(languages))
    one_of: Any = Literal.__getitem__(tuple(q.id for q in questions))
    path: Any = create_model("PathPlan", __base__=PathPlan, question=(one_of, ...))
    paths: Any = GenericAlias(list, path)
    output = create_model(
        "RelationsAnswer", __base__=RelationsAnswer, paths=(paths, ...)
    )
    error = ""
    best: tuple[Weakness, Ontology] | None = None
    for attempt in range(ATTEMPTS):
        answer = await model.ask(task, base + error, output, attempt)
        if answer is None:
            continue
        try:
            ontology = build_ontology(
                name,
                languages,
                questions,
                plan=plan,
                details=details,
                answer=answer,
                within=own,
                frequent=frequent.keys(),
                work=work,
            )
        except ValidationError as exc:
            problems = [str(exc)[:400]]
        else:
            # A relation is kept without a path if a type needs it
            weak = find_problems(ontology)
            errors = [f.message for f in weak if f.code != "relation_without_path"]
            gaps = _gaps(ontology, frequent)
            problems = errors + gaps
            if not problems:
                return ontology
            weakness = Weakness(len(errors), len(gaps))
            if best is None or weakness < best[0]:
                best = weakness, ontology
        error = (
            f"\n\nYour last answer:\n{answer.model_dump_json()}"
            f"\n\nReturn it again with these errors corrected: {'; '.join(problems)}"
        )
    if best is None:
        raise ProposalError("the model gave no valid draft of relations")
    return best[1]
