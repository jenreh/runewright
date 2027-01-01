"""Step 3. Turn many candidates into one small ontology: draft types from the questions, assign every candidate, score the drafts."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from llm import TEXT, ask_all, many, obj, one_of
from project import settings

DRAFTS = 4
PLAN = """You design the entity types of a knowledge graph. You get the questions that the graph must answer and a list of candidate kinds from the documents, with the number of documents, the number of mentions and examples.
Draft 7 to 12 entity types.
- Each type must help to answer at least one question. Together the types must cover all questions.
- Two types must be easy to tell apart from one short sentence. If they are not, use one type.
- Prefer broad types that occur in several documents. Do not make a type for a single product.
- A measured value, a property or a chapter of a document is not a type.
- name: one or two English words in PascalCase. label_de: the German word a customer would use.
- definition: one short sentence. not: one short sentence that names the type it could be confused with and says what belongs there.
- example: one typical example that is not in the list.
- key: the property that identifies one thing, in snake_case, e.g. article_number, or name.
- questions: the ids of the questions it helps to answer."""
PLAN_SCHEMA = obj(
    types=many(
        {
            **obj(
                name=TEXT,
                label_de=TEXT,
                definition=TEXT,
                example=TEXT,
                key=TEXT,
                questions=many(TEXT),
            ),
        }
    )
)
PLAN_SCHEMA["properties"]["types"]["items"]["properties"]["not"] = TEXT
PLAN_SCHEMA["properties"]["types"]["items"]["required"].append("not")
ASSIGN = """You sort candidate kinds into the entity types of a knowledge graph. For each line choose exactly one type.
- Value: a property, a measured value, a setting value or an identifier such as a serial number.
- NotNeeded: parts of the document such as a table, a figure, a chapter or a page, and things that help with none of the questions.
- Other: a relevant thing that fits no type.
"""
norm = lambda s: re.sub(r"[^a-z0-9äöüß]+", " ", s.lower().replace("_", " ")).strip()  # noqa: E731


def load_kinds(cands: list[dict]) -> dict[str, dict]:
    kinds: dict[str, dict] = defaultdict(
        lambda: {"docs": set(), "n": 0, "names": Counter()}
    )
    for c in cands:
        items = (
            [(c["kind"], c.get("kind"))]
            if c["record"] == "table"
            else [(t["kind"], t["name"]) for t in c["things"]]
        )
        items += [
            (f["target_kind"], f["label"])
            for f in c.get("fields", [])
            if f["role"] == "reference" and f["target_kind"]
        ]
        for kind, name in items:
            k = kinds[norm(kind)]
            k["docs"].add(c["document"])
            k["n"] += 1
            k["names"][name] += 1
    kinds.pop("", None)
    return kinds


def line(k: str, v: dict) -> str:
    return f"{k} | {len(v['docs'])} documents | {v['n']} mentions | {', '.join(n for n, _ in v['names'].most_common(4))}"


def score(plan: dict, where: dict[str, str], cands: list[dict], must: set[str]) -> dict:
    """Coverage: things that fit a type. Agreement: the same name always lands in the same type."""
    names: dict[str, Counter] = defaultdict(Counter)
    fits = other = 0
    for c in cands:
        for t in c.get("things", []):
            typ = where.get(norm(t["kind"]), "Other")
            if typ in ("Value", "NotNeeded"):
                continue
            other += typ == "Other"
            fits += typ != "Other"
            names[norm(t["name"])][typ] += 1
    often = [v for v in names.values() if sum(v.values()) >= 3]
    agree = sum(max(v.values()) for v in often) / max(
        1, sum(sum(v.values()) for v in often)
    )
    answered = {q for t in plan["types"] for q in t["questions"]}
    return {
        "types": len(plan["types"]),
        "coverage": fits / max(1, fits + other),
        "agreement": agree,
        "must": len(must & answered) / len(must),
        "split": sorted(
            (
                (n, dict(v))
                for n, v in names.items()
                if sum(v.values()) >= 3 and len(v) > 1
            ),
            key=lambda x: -sum(x[1].values()),
        )[:12],
    }


if __name__ == "__main__":
    run = Path(sys.argv[1])
    project = settings(run)
    must = {q["id"] for q in project["questions"] if q["priority"] == "must"}
    questions = "Questions:\n" + "\n".join(
        f"- {q['id']}: {q['text']}" for q in project["questions"]
    )
    cands = [json.loads(x) for x in (run / "candidates.jsonl").read_text().splitlines()]
    kinds = load_kinds(cands)
    order = sorted(kinds, key=lambda k: (-len(kinds[k]["docs"]), -kinds[k]["n"]))
    frequent = [k for k in order if len(kinds[k]["docs"]) > 1 or kinds[k]["n"] > 3]
    text = (
        questions
        + "\n\nCandidate kinds:\n"
        + "\n".join(line(k, kinds[k]) for k in frequent)
    )
    print("kinds", len(kinds), "shown to the model", len(frequent))
    plans = [
        p for p in ask_all([(PLAN, PLAN_SCHEMA, text, r) for r in range(DRAFTS)]) if p
    ]
    jobs, index = [], []
    for i, p in enumerate(plans):
        names = [t["name"] for t in p["types"]] + ["Value", "NotNeeded", "Other"]
        head = (
            ASSIGN
            + "\n".join(
                f"- {t['name']}: {t['definition']} {t['not']}" for t in p["types"]
            )
            + "\n\n"
            + questions
        )
        for j in range(0, len(order), 40):
            part = order[j : j + 40]
            jobs.append(
                (
                    head,
                    obj(answers=many(obj(kind=TEXT, type=one_of(*names)))),
                    "\n".join(line(k, kinds[k]) for k in part),
                )
            )
            index.append(i)
    where: list[dict] = [{} for _ in plans]
    for i, a in zip(index, ask_all(jobs, 28), strict=False):
        for x in (a or {"answers": []})["answers"]:
            where[i][norm(x["kind"].split("|")[0])] = x["type"]
    best = None
    for i, p in enumerate(plans):
        s = score(p, where[i], cands, must)
        p["score"] = s
        s["value"] = round(s["coverage"] * s["agreement"] * s["must"], 4)
        print(
            f"draft {i}: {s['types']} types, coverage {s['coverage']:.1%}, agreement {s['agreement']:.1%}, must {s['must']:.0%}, score {s['value']}: {[t['name'] for t in p['types']]}"
        )
        if best is None or s["value"] > plans[best]["score"]["value"]:
            best = i
    assert best is not None, "the model gave no draft"
    print("best draft", best)
    [print("  split", x) for x in plans[best]["score"]["split"]]
    (run / "types.json").write_text(
        json.dumps(
            {"plan": plans[best], "assigned": where[best]}, ensure_ascii=False, indent=1
        )
    )
