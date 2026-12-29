"""Step 3, second half. Repair the best draft, then add identity, attributes, relations and question paths, and write the file."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import RESERVED, OntologyFile
from consolidate import ASSIGN, PLAN, PLAN_SCHEMA, line, load_kinds, norm, score
from llm import SPENT, TEXT, ask_all, ask_sure, many, obj, one_of
from project import fill, settings

FIX = (
    PLAN
    + """

You get an existing draft and the problems that were found when the candidates were sorted into it. Return the complete improved draft.
- Keep the types that work. Change as little as possible.
- If many relevant leftovers belong together and help to answer a question, widen the definition of an existing type. Add a type only if no type can hold them.
- If two types are often confused, make their definitions easier to tell apart or merge them."""
)
IDENTITY = """Two {short}s describe two different {subject}s. Both {short}s contain the same name for a thing of the given type. Decide whether both {short}s mean the same thing. You see a passage from each {short}. If you see only one passage, decide what the name would mean in a {short} about another {subject}. Always choose one of the two answers.
- same_thing: e.g. {shared} is the same thing everywhere.
- each_has_its_own: e.g. {own}."""
VALUES = (
    """Which entity type holds {named_values}? Answer none if there is no such type."""
)
MAIN = """Each {short} describes one {subject}. Which entity type holds this {subject}? Answer none if there is no such type."""
ATTR = """You choose the attributes of one entity type in a knowledge graph. Choose only from the candidate columns, at most 5, and only if they describe a thing of this type and help to answer the questions. An empty list is a good answer.
- Merge candidates that mean the same. Leave out the name of the thing, because every thing has a name.
- Leave out everything that another entity type or a relation already covers.
name: English, snake_case, general, never with the name of a product."""
RELS = """You design the relation types of a knowledge graph. You get the entity types, the questions, and pairs of types that occur in the documents with the verbs that were used.
- Define 6 to 14 relation types. Each must be needed for at least one question.
- name: always in English, even if the types are described in another language. UPPER_SNAKE_CASE, a verb phrase in the present tense that is read from source to target.
- pairs: the allowed pairs of source type and target type. Use the pairs from the list if possible. Every entity type must be part of at least one pair, because a thing without relations cannot be found. Use one direction only and never define the opposite relation.
- Two relations between the same two types must have clearly different meanings.
- label_de: the German verb phrase. definition: one short sentence.
- paths: for each question one or more ways through the graph, written as type, relation, type, relation, type. A question with two parts, e.g. where something is and who looks after it, needs a path for each part. A step may go against the direction of a relation. Every relation must be part of at least one path."""


def types_text(plan: dict) -> str:
    return "\n".join(
        f"- {t['name']}: {t['definition']} {t['not']} Questions: {', '.join(t['questions'])}."
        for t in plan["types"]
    )


def assign(plan: dict, order: list[str], kinds: dict, questions: str) -> dict[str, str]:
    names = [t["name"] for t in plan["types"]] + ["Value", "NotNeeded", "Other"]
    head = (
        ASSIGN
        + "\n".join(
            f"- {t['name']}: {t['definition']} {t['not']}" for t in plan["types"]
        )
        + "\n\n"
        + questions
    )
    where: dict[str, str] = {}
    for _ in range(2):  # the second pass asks again for lines without an answer
        rest = [k for k in order if k not in where]
        jobs = [
            (
                head,
                obj(answers=many(obj(kind=TEXT, type=one_of(*names)))),
                "\n".join(line(k, kinds[k]) for k in rest[j : j + 30]),
            )
            for j in range(0, len(rest), 30)
        ]
        for a in ask_all(jobs, 24) if jobs else []:
            where |= {
                norm(x["kind"].split("|")[0]): x["type"]
                for x in (a or {"answers": []})["answers"]
            }
    return where


def problems(where: dict, kinds: dict, cands: list[dict]) -> str:
    other = sorted(
        (k for k in kinds if where.get(k) == "Other"), key=lambda k: -kinds[k]["n"]
    )[:30]
    names: dict[str, Counter] = defaultdict(Counter)
    for c in cands:
        for t in c.get("things", []):
            names[t["name"]][where.get(norm(t["kind"]), "Other")] += 1
    conf: dict[tuple, Counter] = defaultdict(Counter)
    for n, v in names.items():
        for a, b in combinations(sorted(set(v) - {"Other", "Value", "NotNeeded"}), 2):
            conf[(a, b)][n] += min(v[a], v[b])
    top = sorted(conf.items(), key=lambda x: -sum(x[1].values()))[:6]
    return (
        "Relevant leftovers that fit no type:\n"
        + "\n".join(line(k, kinds[k]) for k in other)
        + "\n\nTypes that were confused:\n"
        + "\n".join(
            f"{a} and {b}, e.g. {', '.join(n for n, _ in v.most_common(5))}"
            for (a, b), v in top
        )
    )


def free_name(owner: str, name: str) -> str:
    """Another name for an attribute if runic uses the name itself."""
    if name not in RESERVED:
        return name
    return {"description": "explanation"}.get(name, f"{owner.lower()}_{name}")


if __name__ == "__main__":
    run, target = Path(sys.argv[1]), Path(sys.argv[2])
    project = settings(run)
    must = {q["id"] for q in project["questions"] if q["priority"] == "must"}
    questions = "Questions:\n" + "\n".join(
        f"- {q['id']}: {q['text']}" for q in project["questions"]
    )
    cands = [json.loads(x) for x in (run / "candidates.jsonl").read_text().splitlines()]
    kinds = load_kinds(cands)
    order = sorted(kinds, key=lambda k: (-len(kinds[k]["docs"]), -kinds[k]["n"]))
    state = json.loads((run / "types.json").read_text())
    plan, where, log = state["plan"], state["assigned"], []

    for round_ in range(1, 1 if state.get("repaired") else 4):
        text = f"{questions}\n\nDraft:\n{types_text(plan)}\n\n{problems(where, kinds, cands)}"
        best = (plan["score"]["value"], plan, where)
        for fix in [
            p for p in ask_all([(FIX, PLAN_SCHEMA, text, r) for r in range(2)]) if p
        ]:
            w = assign(fix, order, kinds, questions)
            s = fix["score"] = score(fix, w, cands, must)
            s["value"] = round(s["coverage"] * s["agreement"] * s["must"], 4)
            print(
                f"round {round_}: {s['types']} types, coverage {s['coverage']:.1%}, agreement {s['agreement']:.1%}, score {s['value']}: {[t['name'] for t in fix['types']]}"
            )
            if s["value"] > best[0] and s["types"] <= 15:
                best = (s["value"], fix, w)
        if best[1] is plan:
            break
        plan, where = best[1], best[2]
    (run / "types.json").write_text(
        json.dumps(
            {"plan": plan, "assigned": where, "repaired": True},
            ensure_ascii=False,
            indent=1,
        )
    )

    # identity and attributes, one closed question per type
    examples = {
        t["name"]: [
            n
            for n, _ in sum(
                (kinds[k]["names"] for k in kinds if where.get(k) == t["name"]),
                Counter(),
            ).most_common(8)
        ]
        for t in plan["types"]
    }
    fields: dict[str, dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    for c in cands:
        if c["record"] == "table":
            for f in c["fields"]:
                if (
                    f["role"] not in ("ignore", "reference", "name")
                    and c["layout"] == "rows_are_things"
                ):
                    fields[where.get(norm(c["kind"]), "Other")][
                        f"{f['name']} ({f['role']}{', ' + f['unit'] if f['unit'] else ''})"
                    ][c["document"]] += 1
    said: dict[tuple, dict[str, str]] = defaultdict(
        dict
    )  # where a name stands in each document
    for c in cands:
        for t in c.get("things", []):
            said[(where.get(norm(t["kind"]), "Other"), norm(t["name"]))].setdefault(
                c["document"], f"{t['name']} | {t['quote'][:240]}"
            )
    names5 = [
        (t["name"], n)
        for t in plan["types"]
        for n in sorted(
            (n for x, n in said if x == t["name"]),
            key=lambda n: (
                -min(len(said[(t["name"], n)]), 2),
                -sum(
                    v
                    for m, v in Counter(map(norm, examples[t["name"]])).items()
                    if m == n
                ),
                n,
            ),
        )[:5]
    ]

    def passages(t: str, n: str) -> str:
        first = list(said[(t, n)].values())[:2]
        return "\n".join(f"Passage {i}: {q}" for i, q in enumerate(first, 1))

    others = types_text(plan)
    jobs = [
        (
            fill(IDENTITY, project),
            obj(answer=one_of("same_thing", "each_has_its_own")),
            f"Type {t}\nName: {n}\n{passages(t, n)}",
        )
        for t, n in names5
    ]
    jobs += [
        (
            ATTR,
            obj(
                attributes=many(
                    obj(
                        name=TEXT,
                        type=one_of("text", "number", "date", "yes_no"),
                        unit=TEXT,
                    )
                )
            ),
            f"{questions}\n\nAll types:\n{others}\n\nChoose for the type {t['name']}.\nCandidate columns: "
            + (
                "; ".join(
                    sorted(fields[t["name"]], key=lambda x: -len(fields[t["name"]][x]))[
                        :40
                    ]
                )
                or "none"
            ),
        )
        for t in plan["types"]
    ]
    jobs += [
        (
            fill(p, project),
            obj(type=one_of(*(t["name"] for t in plan["types"]), "none")),
            others,
        )
        for p in (VALUES, MAIN)
    ]  # the main type is usually known, because the collected terms are already sorted
    answers = ask_all(jobs, 24)
    votes: dict[str, Counter] = defaultdict(Counter)
    for (t, _), x in zip(names5, answers, strict=False):
        votes[t][(x or {"answer": "no answer"})["answer"]] += 1
    attrs = [a or {"attributes": []} for a in answers[len(names5) : -2]]
    holder, main = ((a or {"type": "none"})["type"] for a in answers[-2:])
    if (known := where.get(norm(project["profile"]["subject"]))) in examples:
        main = known
    if (
        holder in (main, "none") and "NamedValue" not in examples
    ):  # values need a type of their own, or the graph cannot say which value belongs to which thing
        extra = {
            "name": "NamedValue",
            "label_de": "Kennwert",
            "definition": f"A value of a {project['profile']['subject']} with a name and mostly a number and a unit, from: {project['profile']['named_values']}",
            "not": f"The {project['profile']['subject']} itself, a part of it, or a text without a value.",
            "example": project["profile"]["value"],
            "key": "",
            "questions": ["every question about a value or a limit"],
        }
        plan["types"].append(extra)
        attrs.append({"attributes": []})
        examples["NamedValue"], holder = [], "NamedValue"
        votes["NamedValue"]["each_has_its_own"] += 1
        where = {k: "NamedValue" if v == "Value" else v for k, v in where.items()}
        others = types_text(plan)
    columns = {
        f["name"]
        for c in cands
        for f in c.get("fields", [])
        if f["role"] == "identifier"
    }

    # pairs of types that are connected in the documents
    pair: dict[tuple, Counter] = defaultdict(Counter)
    pdocs: dict[tuple, set] = defaultdict(set)
    for c in cands:
        typ = {
            norm(t["name"]): where.get(norm(t["kind"]), "Other")
            for t in c.get("things", [])
        }
        for r in c.get("relations", []):
            a, b = typ.get(norm(r["source"])), typ.get(norm(r["target"]))
            if a and b and not {a, b} & {"Other", "Value", "NotNeeded"}:
                pair[(a, b)][r["relation"]] += 1
                pdocs[(a, b)].add(c["document"])
    listed = sorted(pair, key=lambda p: (-len(pdocs[p]), -sum(pair[p].values())))[:60]
    base = (
        f"{questions}\n\nEntity types:\n{types_text(plan)}\n\nPairs in the documents:\n"
        + "\n".join(
            f"{a} -> {b} | {len(pdocs[(a, b)])} documents | {sum(pair[(a, b)].values())} times | {', '.join(v for v, _ in pair[(a, b)].most_common(6))}"
            for a, b in listed
        )
    )
    names = one_of(*(t["name"] for t in plan["types"]))
    schema = obj(
        relations=many(
            obj(
                name=TEXT,
                label_de=TEXT,
                definition=TEXT,
                pairs=many(obj(source=names, target=names)),
            )
        ),
        paths=many(
            obj(
                question=one_of(*(q["id"] for q in project["questions"])),
                path=many(TEXT),
            )
        ),
    )

    types: list[dict[str, Any]] = []
    for i, (t, a) in enumerate(zip(plan["types"], attrs, strict=False), 1):
        props = {
            x["name"]: x
            for x in a["attributes"]
            if x["name"] not in ("name", norm(t["name"]).replace(" ", "_") + "_name")
        }
        if t["key"] in columns:  # an identifier that is a column in at least one table
            props = {t["key"]: {"name": t["key"], "type": "text", "unit": ""}} | props
        if (
            t["name"] == holder
        ):  # one general type instead of one attribute for every measured property
            props = {
                k: {"name": k, "type": "text", "unit": ""}
                for k in ("value", "condition")
            }
        item = {
            "id": f"t{i:02}",
            "name": t["name"],
            "label": {
                "en": re.sub(r"(?<=[a-z])(?=[A-Z])", " ", t["name"]).capitalize(),
                "de": t["label_de"],
            },
            "definition": t["definition"],
            "not": t["not"],
            "examples": [t["example"]],
        }
        if t["key"] in props and t["key"] not in RESERVED:
            item["key"] = t["key"]
        elif (
            votes[t["name"]]["each_has_its_own"] > votes[t["name"]]["same_thing"]
            and t["name"] != main
            and main != "none"
        ):
            item["within"] = main
        print(
            "  ",
            t["name"],
            dict(votes[t["name"]]),
            "key",
            item.get("key"),
            "within",
            item.get("within"),
            list(props),
        )
        item["attributes"] = [
            {
                "name": free_name(t["name"], x["name"]),
                "type": x["type"],
                **({"unit": x["unit"]} if x["unit"] else {}),
            }
            for x in props.values()
        ]
        types.append(item | {"status": "proposed"})
    error = ""
    for attempt in range(
        4
    ):  # code checks the answer and returns the error text to the model
        out = ask_sure(RELS, schema, base + error, attempt)
        rels: list[dict[str, Any]] = [
            {
                "id": f"r{i:02}",
                "name": r["name"],
                "label": {
                    "en": r["name"].replace("_", " ").lower(),
                    "de": r["label_de"],
                },
                "pairs": [[p["source"], p["target"]] for p in r["pairs"]],
                "definition": r["definition"],
                "status": "proposed",
            }
            for i, r in enumerate(out["relations"], 1)
        ]
        path: dict[str, list] = defaultdict(list)
        for p in out["paths"]:
            if p["path"] not in path[p["question"]]:
                path[p["question"]].append(p["path"])
        doc = {
            "format": "runewright/1",
            "id": project["id"],
            "version": "0.1.0",
            **({"main": main} if main != "none" else {}),
            "languages": ["en", "de"],
            "questions": [
                {
                    **{k: q[k] for k in ("id", "text", "priority")},
                    "paths": path[q["id"]],
                }
                for q in project["questions"]
            ],
            "types": types,
            "relations": rels,
        }
        try:
            OntologyFile.model_validate(doc)
            missing = [
                q["id"]
                for q in doc["questions"]
                if (q["priority"] == "must" and not q["paths"])
                or len(q["paths"][0]) < 3
            ]
            unused = {r["name"] for r in rels} - {
                step for ways in path.values() for way in ways for step in way[1::2]
            }
            alone = {t["name"] for t in types} - {
                t for r in rels for pair_ in r["pairs"] for t in pair_
            }
            foreign = [
                r["name"]
                for r in rels
                if re.search(
                    r"(^|_)(FUER|DURCH|VON|AUF|AUS|WIRD|HAT|GILT|EIN|UND|DER|DIE|DAS)(_|$)",
                    r["name"],
                )
            ]
            if (
                not missing
                and len(rels) <= 20
                and ((not unused and not alone and not foreign) or attempt > 2)
            ):
                break
            found = {
                "must questions without a path": missing,
                "relations that are in no path": sorted(unused),
                "types without any relation": sorted(alone),
                "names that are not English": foreign,
                "more than 20 relations": [len(rels)] if len(rels) > 20 else [],
            }
            error = (
                "\n\nYour last answer:\n"
                + json.dumps(out, ensure_ascii=False)
                + "\n\nReturn it again with these errors corrected: "
                + "; ".join(
                    f"{k}: {', '.join(map(str, v))}" for k, v in found.items() if v
                )
            )
        except ValueError as e:
            error = "\n\nYour last answer had an error: " + str(e)[:400]
        print("  structure check failed:", error[-300:])
    else:
        sys.exit("no valid ontology after four attempts")
    target.write_text(
        "# Written by prototype/draft.py from the candidates of the small model. Status of every item: proposed.\n"
        + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=220)
    )
    support = {
        r["name"]: {
            f"{a}->{b}": len(pdocs[(a, b)] | pdocs[(b, a)]) for a, b in r["pairs"]
        }
        for r in rels
    }
    (run / "support.json").write_text(json.dumps(support, indent=1))
    print("valid file written:", len(types), "types,", len(rels), "relations;", SPENT)
    print(
        "pairs with support in fewer than two documents:",
        {
            k: [p for p, n in v.items() if n < 2]
            for k, v in support.items()
            if min(v.values()) < 2
        },
    )
