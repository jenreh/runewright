"""Draft types, attributes and relations, and let code check each answer."""

from types import GenericAlias
from typing import Any, Literal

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
    usable_types,
)
from runewright.proposing.calls import Limited, gather
from runewright.proposing.candidates import Candidates, group_kinds, norm
from runewright.proposing.domain import (
    Assigned,
    Assignment,
    Details,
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
            if not score.leftovers and not score.confused and score.must == 1:
                break
            problems = "\n".join(
                [
                    "Leftovers that fit no type:",
                    *(_line(k, self.kinds[k]) for k in score.leftovers[:30]),
                    "Names that got several types:",
                    *(f"{n}: {', '.join(t)}" for n, t in score.confused.items()),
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
        known = {field_name(f.name, title) for f in fields}
        attributes = [
            a for a in answer.attributes if field_name(a.name, title) in known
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
) -> Ontology:
    """Ask for relations and paths until the structure check passes."""
    pairs: dict[tuple[str, str], list[str]] = {}
    for source, verb, target, _ in found.links:
        a, b = where.get(norm(source), "Other"), where.get(norm(target), "Other")
        if not {a, b} & NOT_TYPES:
            pairs.setdefault((a, b), []).append(verb)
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
    error, last = "", None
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
            )
        except ValidationError as exc:
            problems = [str(exc)[:400]]
        else:
            last = ontology
            problems = [f.message for f in find_problems(ontology)]
            if not problems:
                return ontology
        error = (
            f"\n\nYour last answer:\n{answer.model_dump_json()}"
            f"\n\nReturn it again with these errors corrected: {'; '.join(problems)}"
        )
    if last is None:
        raise ProposalError("the model gave no valid draft of relations")
    return last
