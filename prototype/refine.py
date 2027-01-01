"""Step 5, second half. The small model proposes corrections for the gaps in the filled graph. Code checks each one. A person accepts or rejects them.

python refine.py <run folder> <ontology> <decisions.jsonl to write>"""

from __future__ import annotations

import copy
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import RESERVED, OntologyFile, load
from consolidate import norm
from decide import apply
from llm import SPENT, TEXT, ask_all, many, obj, one_of

REFINE = """You improve the ontology of a knowledge graph. The graph was filled from the documents with this ontology, and code found the gaps that are listed below. Propose at most 10 changes that close the largest gaps and help to answer the project questions.
Kinds of change:
- add_pair: allow a relation between one more pair of types. Give relation, source, target and a definition that covers all its pairs.
- add_relation: a new relation for a pair of types that no relation can hold. Give relation (new name in UPPER_SNAKE_CASE), label_de, source, target and definition.
- add_attribute: a type loses values because it has no attribute for them. Give type and attribute (snake_case) with a name that says what it holds, e.g. version. Never use the name value.
- clarify_type: relevant things fit no type, or two types are mixed up. Give type, the complete new definition and the complete new not (what belongs to which other type).
- add_path: one more way through the graph that answers a question. Give question and path as type, relation, type, relation, type. You may use relations that you add here.
Rules:
- Prefer few general changes. Do not add a type. Do not define the opposite of a relation that exists.
- If many things of a type have no relation, find out from the examples what they belong to.
- Every relation that you add must be used in the path of a question.
- Leave fields empty that a change does not need. reason: one short sentence that names the gap."""


PATTERN = """You see names of things of one entity type from documents, and names of things of other types. Decide whether most names of the type follow a fixed written form that code can find, e.g. the numbers of technical standards.
If yes, write one Python regular expression that finds this form inside running text. It must cover the common variants, and it must not match ordinary words or the names of the other types. If the names are ordinary words or proper names, answer with an empty pattern."""


def patterns(o: OntologyFile, graph: dict) -> list[dict]:
    """The model writes a search pattern. Code keeps it only if it finds the names of this type and almost nothing else."""
    names = {
        t.name: sorted(
            {n["name"] for n in graph["nodes"].values() if n["type"] == t.name}
        )
        for t in o.usable()
    }
    todo = [t.name for t in o.usable() if not t.pattern and len(names[t.name]) >= 10]
    others = lambda t: [n for u in names if u != t for n in names[u]]  # noqa: E731
    pick = lambda v, k: v[:: max(1, len(v) // k)][:k]  # noqa: E731
    jobs = [
        (
            PATTERN,
            obj(pattern=TEXT),
            f"Type {t}\n"
            + "\n".join(pick(names[t], 60))
            + "\n\nNames of other types\n"
            + "\n".join(pick(others(t), 60)),
            r,
        )
        for t in todo
        for r in range(3)
    ]
    best: dict[str, tuple] = {}
    for (_, _, _, _), t, a in zip(
        jobs, [t for t in todo for _ in range(3)], ask_all(jobs, 16), strict=False
    ):
        try:
            rule = re.compile((a or {"pattern": ""})["pattern"])
        except re.error:
            continue
        if not rule.pattern or rule.search(""):
            continue
        own, wrong = (
            sum(bool(rule.search(n)) for n in v) / max(1, len(v))
            for v in (names[t], others(t))
        )
        print(
            f"  pattern for {t}: finds {own:.0%} of its names and {wrong:.1%} of the others: {rule.pattern[:120]}"
        )
        if own >= 0.5 and wrong <= 0.02 and own > best.get(t, (0,))[0]:
            best[t] = (own, rule.pattern)
    return [
        {
            "id": "",
            "list": "types",
            "action": "set",
            "item": t,
            "field": "pattern",
            "value": v,
            "by": "small model",
            "reason": f"{own:.0%} of the names have a fixed form, so code can find them inside values.",
        }
        for t, (own, v) in best.items()
    ]


USE = """You see one step of a knowledge graph and the project questions. Choose the question that this step helps to answer most. Choose none if it helps with no question."""


def unused(doc: dict) -> list[dict]:
    """A pair of types that is in no path is never read when a question is answered. One closed question for each such pair."""
    steps = {
        (p[i], p[i + 1], p[i + 2])
        for q in doc["questions"]
        for p in q["paths"]
        for i in range(0, len(p) - 2, 2)
    }
    todo = [
        (a, r["name"], b, r["definition"])
        for r in doc["relations"]
        for a, b in r["pairs"]
        if (a, r["name"], b) not in steps and (b, r["name"], a) not in steps
    ]
    listed = "\n".join(f"- {q['id']}: {q['text']}" for q in doc["questions"])
    log = []
    paths = {q["id"]: list(q["paths"]) for q in doc["questions"]}
    for (a, rel, b, _), x in zip(
        todo,
        ask_all(
            [
                (
                    USE,
                    obj(question=one_of(*paths, "none")),
                    f"Step: {a} {rel} {b}. {d}\n\nQuestions:\n{listed}",
                )
                for a, rel, b, d in todo
            ],
            16,
        )
        if todo
        else [],
        strict=False,
    ):
        if x and x["question"] != "none":
            paths[x["question"]].append([a, rel, b])
            log.append(
                {
                    "id": "",
                    "list": "questions",
                    "action": "set",
                    "item": x["question"],
                    "field": "paths",
                    "value": list(paths[x["question"]]),
                    "by": "small model",
                    "reason": f"The pair {a} {rel} {b} was in no path, so no question could use it.",
                }
            )
    return log


def gaps(o: OntologyFile, graph: dict, rows: list[dict], rules: dict[str, str]) -> str:
    nodes, linked = graph["nodes"], {k for e in graph["edges"] for k in (e[0], e[2])}
    out = ["Things without any relation:"]
    for t in (t.name for t in o.usable()):
        mine = [k for k in nodes if nodes[k]["type"] == t]
        free = sorted(
            (k for k in mine if k not in linked), key=lambda k: -len(nodes[k]["seen"])
        )
        out.append(
            f"- {t}: {len(free)} of {len(mine)}"
            + "".join(
                f'\n    "{nodes[k]["name"][:60]}" in: {" ".join(nodes[k]["seen"][0][2].split())[:140]}'
                for k in free[:5]
            )
        )
    known = {(nodes[k]["type"], norm(nodes[k]["name"])) for k in linked if k in nodes}
    allowed_pairs = {
        p for r in o.relations for a, b in r.pairs for p in ((a, b), (b, a))
    }
    near: dict[tuple, dict] = defaultdict(dict)
    for x in rows:
        ents = {
            (e["type"], norm(e["name"])): e
            for e in x["entities"]
            if e["type"] != "Other"
        }
        for (t, n), e in ents.items():
            for (u, _), other in ents.items():
                if (t, n) not in known and u != t and (t, u) not in allowed_pairs:
                    near[(t, u)].setdefault(
                        n,
                        f'"{e["name"][:40]}" and "{other["name"][:40]}" in: {" ".join(e["quote"].split())[:120]}',
                    )
    out.append(
        "\nPairs of types that no relation connects. The first thing has no relation at all, and the second stands in the same passage:"
    )
    out += [
        f"- {t} and {u}: {len(v)} things, e.g. {'; '.join(list(v.values())[:2])}"
        for (t, u), v in sorted(near.items(), key=lambda x: -len(x[1]))[:10]
    ]
    refused: dict[tuple, list] = defaultdict(list)
    for x in rows:
        for r in x.get("refused", []):
            refused[(r["source_type"], r["rel_type"], r["target_type"])].append(
                (
                    x["document"],
                    r,
                )
            )
    out.append(
        "\nRelations that the model read in the text but that the ontology does not allow:"
    )
    for (a, rel, b), v in sorted(
        refused.items(), key=lambda kv: (-len({d for d, _ in kv[1]}), -len(kv[1]))
    )[:14]:
        r = v[0][1]
        out.append(
            f'- {a} {rel} {b}: {len(v)} times in {len({d for d, _ in v})} documents, e.g. "{r["source"][:40]}" to "{r["target"][:40]}" in: {" ".join(r["quote"].split())[:120]}'
        )
    lost: dict[tuple, Counter] = defaultdict(Counter)
    attrs = {t.name: {a.name for a in t.attributes} for t in o.usable()}
    for n in nodes.values():
        for p, v in n["props"].items():
            if p not in attrs[n["type"]]:
                lost[(n["type"], p)][f"{n['name'][:30]} = {v[:40]}"] += 1
    out.append("\nValues that were lost because the type has no attribute for them:")
    out += [
        f"- {t}.{p}: {len(v)} values, e.g. {'; '.join(list(v)[:3])}"
        for (t, p), v in sorted(lost.items(), key=lambda x: -len(x[1]))[:8]
    ]
    other: dict[str, set] = defaultdict(set)
    say = {}
    for x in rows:
        for e in x["entities"]:
            if e["type"] == "Other":
                other[e["name"]].add(x["document"])
                say[e["name"]] = " ".join(e["quote"].split())[:100]
    out.append("\nThings that fit no type:")
    out += [
        f'- "{n[:50]}" in: {say[n]}'
        for n in sorted(other, key=lambda n: (-len(other[n]), n))[:20]
    ]
    for (
        t,
        rule,
    ) in (
        rules.items()
    ):  # names with a fixed form that stand inside the values of other things
        inside: dict[str, list] = defaultdict(list)
        for n in nodes.values():
            if n["type"] != t and (
                hit := re.search(rule, " ".join(map(str, n["props"].values())))
            ):
                inside[n["type"]].append(
                    f"{hit.group(0)} in the values of {n['name'][:40]}"
                )
        allowed = {a for r in o.relations for a, b in r.pairs if b == t} | {
            b for r in o.relations for a, b in r.pairs if a == t
        }
        if missing := {k: v for k, v in inside.items() if k not in allowed}:
            out.append(
                f"\nNames of type {t} that stand inside the values of other things, but no relation connects the two types:"
            )
            out += [
                f"- {k} and {t}: {len(v)} times, e.g. {'; '.join(v[:3])}"
                for k, v in sorted(missing.items(), key=lambda x: -len(x[1]))
            ]
    count = Counter(e[1] for e in graph["edges"])
    out.append(
        "\nHow often each relation was used: "
        + ", ".join(f"{r.name} {count[r.name]}" for r in o.relations)
    )
    return "\n".join(out)


def decisions(o: OntologyFile, doc: dict, answer: dict) -> list[dict]:
    """Turns each proposal into log entries of decide.py and keeps it only if the ontology stays valid."""
    doc, log = copy.deepcopy(doc), []
    for c in answer["changes"]:
        rel = next((r for r in doc["relations"] if r["name"] == c["relation"]), None)
        typ = next((t for t in doc["types"] if t["name"] == c["type"]), None)
        why = {"by": "small model", "reason": c["reason"]}
        new: list[dict] = []
        if (
            c["kind"] == "add_pair"
            and rel
            and [c["source"], c["target"]] not in rel["pairs"]
            and [c["target"], c["source"]] not in rel["pairs"]
        ):
            new = [
                {
                    "list": "relations",
                    "action": "set",
                    "item": rel["name"],
                    "field": "pairs",
                    "value": [*rel["pairs"], [c["source"], c["target"]]],
                }
            ]
            new += (
                [
                    {
                        "list": "relations",
                        "action": "set",
                        "item": rel["name"],
                        "field": "definition",
                        "value": c["definition"],
                    }
                ]
                if c["definition"]
                else []
            )
        elif c["kind"] == "add_relation" and not rel and c["definition"]:
            number = max(int(r["id"][1:]) for r in doc["relations"]) + 1
            new = [
                {
                    "list": "relations",
                    "action": "add",
                    "item": c["relation"],
                    "value": {
                        "id": f"r{number:02}",
                        "name": c["relation"],
                        "label": {
                            "en": c["relation"].replace("_", " ").lower(),
                            "de": c["label_de"],
                        },
                        "pairs": [[c["source"], c["target"]]],
                        "definition": c["definition"],
                        "status": "proposed",
                    },
                }
            ]
        elif (
            c["kind"] == "add_attribute"
            and typ
            and c["attribute"]
            and c["attribute"]
            not in {a["name"] for a in typ.get("attributes", [])} | {"value"} | RESERVED
        ):  # only one type holds values
            new = [
                {
                    "list": "types",
                    "action": "add_attribute",
                    "item": typ["name"],
                    "value": {"name": c["attribute"], "type": "text"},
                }
            ]
        elif c["kind"] == "clarify_type" and typ and c["definition"] and c["not"]:
            new = [
                {
                    "list": "types",
                    "action": "set",
                    "item": typ["name"],
                    "field": f,
                    "value": c[f],
                }
                for f in ("definition", "not")
            ]
        elif c["kind"] == "add_path" and len(c["path"]) > 2:
            q = next((q for q in doc["questions"] if q["id"] == c["question"]), None)
            new = (
                [
                    {
                        "list": "questions",
                        "action": "set",
                        "item": q["id"],
                        "field": "paths",
                        "value": [*q["paths"], c["path"]],
                    }
                ]
                if q and c["path"] not in q["paths"]
                else []
            )
        trial = copy.deepcopy(doc)
        try:
            [apply(trial, d) for d in new]
            OntologyFile.model_validate(trial)
        except (ValueError, StopIteration) as e:
            print(
                "  refused:",
                c["kind"],
                c["relation"] or c["type"] or c["path"],
                str(e).split("\n")[-2 if "\n" in str(e) else 0][:120],
            )
            continue
        if not new:
            print("  no effect:", c["kind"], c["relation"] or c["type"] or c["path"])
            continue
        doc = trial
        log += [{"id": "", **d, **why} for d in new]
    return log


if __name__ == "__main__":
    folder, source, target = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    o, doc = load(source), yaml.safe_load(Path(source).read_text())
    graph = json.loads((folder / "graph.json").read_text())
    rows = [
        json.loads(x) for x in (folder / "extracted-all.jsonl").read_text().splitlines()
    ]
    names = [t.name for t in o.usable()]
    schema = obj(
        changes=many(
            {
                **obj(
                    kind=one_of(
                        "add_pair",
                        "add_relation",
                        "add_attribute",
                        "clarify_type",
                        "add_path",
                    ),
                    relation=TEXT,
                    label_de=TEXT,
                    source=one_of(*names, ""),
                    target=one_of(*names, ""),
                    type=one_of(*names, ""),
                    attribute=TEXT,
                    definition=TEXT,
                    question=one_of(*(q.id for q in o.questions), ""),
                    path=many(TEXT),
                    reason=TEXT,
                )
            }
        )
    )
    item = schema["properties"]["changes"]["items"]
    item["properties"]["not"] = TEXT
    item["required"].append("not")
    forms = patterns(o, graph)
    rules = {t.name: t.pattern for t in o.usable() if t.pattern} | {
        d["item"]: d["value"] for d in forms
    }
    text = (
        "Project questions and their paths:\n"
        + "\n".join(
            f"- {q.id}: {q.text} {' or '.join(' > '.join(p) for p in q.paths)}"
            for q in o.questions
        )
        + "\n\n"
        + o.card()
        + "\n\n"
        + gaps(o, graph, rows, rules)
    )
    (folder / "gaps-for-model.txt").write_text(text)
    both = [
        c
        for a in ask_all([(REFINE, schema, text, r) for r in range(3)])
        if a
        for c in a["changes"]
    ]  # several calls find more gaps than one
    seen, changes = set(), []
    for c in both:  # the first definition of a type counts, and a new relation only if no other new one connects the same types
        mark = (
            (c["kind"], c["type"])
            if c["kind"] == "clarify_type"
            else (c["kind"], *sorted((c["source"], c["target"])))
            if c["kind"] == "add_relation"
            else None
        )
        if mark and mark in seen:
            continue
        seen.add(mark)
        changes.append(c)
    changes.sort(
        key=lambda c: (
            "add_relation",
            "add_pair",
            "add_attribute",
            "clarify_type",
            "add_path",
        ).index(c["kind"])
    )  # paths may use the new relations
    best = decisions(o, doc, {"changes": changes}) + forms
    done = copy.deepcopy(doc)
    [apply(done, d) for d in best]
    best += unused(done)
    start = len(target.read_text().splitlines()) if target.exists() else 0
    with target.open("a") as f:
        for n, d in enumerate(best, start + 1):
            f.write(json.dumps(d | {"id": f"d{n:02}"}, ensure_ascii=False) + "\n")
            print(
                d["list"],
                d["action"],
                d["item"],
                d.get("field", ""),
                json.dumps(d["value"], ensure_ascii=False)[:200],
                "|",
                d["reason"][:140],
            )
    print(len(best), "decisions proposed;", SPENT)
