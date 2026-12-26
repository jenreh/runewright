"""Step 7. Questions that need a complete list or a count, answered from the graph and from the text for comparison.

python lists.py <run folder> <ontology> <groups, e.g. AB> [ways, e.g. graph,text30] [--trace]

The graph comes from graph.json, which load.py writes. It holds the same things and relations that are stored in runic."""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import OntologyFile, load  # noqa: E402
from consolidate import norm  # noqa: E402
from extract import MODEL, many_things  # noqa: E402
from llm import SPENT, TEXT, ask_all, many, obj, one_of  # noqa: E402
from load import Search  # noqa: E402
from project import fill, read, settings, spoken  # noqa: E402

LIST = """Answer the question with a complete list. Use only the given text.
- items: every thing that the question asks for, each once, with its name as in the text. Join different spellings of the same thing. Leave the list empty if the text does not contain the answer.
- count: the number of items."""

WORDS = """A user asks for a complete list or a count about a set of {documents}. A word search has to find every passage that contains a part of the answer.
- words: 5 to 15 search words. Take words from the question and words that stand in or beside the wanted things, e.g. usual abbreviations or typical names, in the languages of the documents, which are {languages}.
- about: the {subject}s that the question is limited to. Leave the list empty if the question is about all of them."""

PLAN = """A user asks for a complete list or a count about a set of {documents}. A knowledge graph holds things of these types. Say how code has to collect the answer.

{card}

- types: the types that the things in the question can have. Take a second or third type if the things can also be stored there. If the user asks which {documents} or {subject}s name something, give the types of that something.
- about: the {subject}s that the question is limited to. Leave the list empty if the question is about all of them.
- at_least: in how many different {documents} a thing must be named to belong to the answer. Use 1 if the question does not ask for this. Use 2 for things that two {documents} have in common.
- answer: "things" if the user wants the things themselves, "{documents}" if the user wants to know which {documents} or {subject}s fit."""

EXACT = """
- value: the exact value that the wanted things must have, with its unit, if the question names one, e.g. "5 bar". Leave it empty if the question names no value or asks for more or less than a value."""

PICK = """The lines show things from a knowledge graph, in the order of the {documents}. Each line has the name and type of the thing, the {documents} that name it, the section, the sentence that introduces the list if there is one, and a passage. Choose every line whose thing fits the question.
Look only at what the thing is and at its section and introduction. Code checks later in how many {documents} a thing is named, so ignore that part of the question. Give the numbers of the lines."""

NAME = """The lines were already chosen as the answer to the question. Join the lines that name exactly the same thing in a different spelling or language, and give each thing one short name as in the lines. If the question asks for a certain detail of the things, e.g. their price, give that detail from the line in place of the name. Things with different numbers are different things. Every line must be in exactly one group or in left_out. Put a line in left_out only if the thing is not of the kind that the question asks for."""

MISSING = """The question asks for a complete list. The first list was already found. Read the passages and give only further things that belong to the answer and are not in the first list, not even in a different spelling or language. Often nothing is missing. Then return an empty list."""


def subject_names(run: Path) -> dict[str, str]:
    return {
        d: v["name"] for d, v in json.loads((run / "subjects.json").read_text()).items()
    }


def pattern(name: str) -> str:
    """How to find a name in a text. A name with a long number is found by the number, e.g. 60068-2-64."""
    number = re.search(r"\d{4,}(?:[-./]\d+)*", name)
    core = number[0] if number else name.strip(" -•")
    return (
        r"(?<![\w])"
        + r"[\s\u00a0-]*".join(map(re.escape, re.split(r"[\s\u00a0]+", core)))
        + r"(?![\w]|[-.]\d)"
    )


MOST = 400  # more things than this are first sorted by a word search, because the model has to read every line


def links(graph: dict, question: str, subj: dict[str, str]) -> dict[str, list[str]]:
    """Relations to a thing that the question names, e.g. COMPATIBLE_WITH SRC-ZSX-W1. The products that the documents describe do not count, because most things are linked to them."""
    asked = f" {norm(question)} "
    named = {
        k
        for k, n in graph["nodes"].items()
        if len(norm(n["name"])) > 4
        and f" {norm(n['name'])} " in asked
        and n["name"] not in subj.values()
    }
    out: dict[str, list[str]] = defaultdict(list)
    for a, rel, b, *_ in graph["edges"]:
        for x, y in ((a, b), (b, a)):
            if y in named and x not in named:
                out[x].append(f"{rel} {graph['nodes'][y]['name']}")
    return out


def values(graph: dict, types: list[str], question: str, words: str) -> dict[str, str]:
    """The two values of a model that fit the question best, e.g. its cooling capacity. Only for values that code read from a table with one model in each column, because their names end with the name of the model."""
    own = [
        (a, b)
        for a, rel, b, *_ in graph["edges"]
        if graph["nodes"][a]["type"] in types
        and graph["nodes"][b]["props"].get("value")
        and graph["nodes"][b]["name"].endswith(f" {graph['nodes'][a]['name']}")
    ]
    search = Search([(a, graph["nodes"][b]["name"], b) for a, b in own])
    ask, more, best = (
        set(search.words(question)),
        set(search.words(words)),
        defaultdict(list),
    )
    for a, bag, b in search.items:
        if (
            p := search.points(bag, ask) + search.points(bag, more - ask) / 4
        ) > 0:  # the words of the question count most
            best[a].append((p, b))
    return {
        a: "; ".join(
            f"{graph['nodes'][b]['name'].removesuffix(graph['nodes'][a]['name']).strip()} = {graph['nodes'][b]['props']['value'][:60]}"
            for _, b in sorted(v, key=lambda x: (-x[0], x[1]))[:2]
        )
        for a, v in best.items()
    }


def collect(
    graph: dict,
    types: list[str],
    docs: set[str],
    subj: dict[str, str],
    *,
    records: list[dict],
    whole: dict[str, str],
    question: str,
    words: str,
) -> list[dict]:
    """Every thing of these types in these documents, in the order of the documents. Only more than MOST things are cut, and things that are linked to a thing in the question always stay."""
    several = many_things(records)
    out, near = [], links(graph, question, subj) if several else {}
    nodes, measured = (
        {k: n for k, n in graph["nodes"].items() if n["type"] in types},
        values(graph, types, question, words),
    )
    if (
        tied := {
            k
            for k in near
            if k in nodes and any(MODEL.fullmatch(x.split(" ", 1)[1]) for x in near[k])
        }
    ):  # a document with many models does not tell which things belong to one model, so the relations have to
        nodes = {k: n for k, n in nodes.items() if k in tied}
    if len(nodes) > MOST:
        here = {k: n for k, n in nodes.items() if {s[0] for s in n["seen"]} & docs}
        if len(here) > MOST:
            best = Search(
                [
                    (
                        k,
                        f"{n['name']} {n['props'].get('value') or ''} {n['seen'][0][2] if n['seen'] else ''} {measured.get(k, '')}",
                        k,
                    )
                    for k, n in here.items()
                ]
            ).best(f"{question} {words}", MOST)
            here = {
                k: here[k]
                for k in list(
                    dict.fromkeys(
                        [
                            *(k for k in near if k in here),
                            *(k for k in best if k in measured),
                            *best,
                            *here,
                        ]
                    )
                )[:MOST]
            }
        nodes = here
    for key, n in nodes.items():
        seen = {s[0] for s in n["seen"]} | (
            {d for d, t in whole.items() if re.search(pattern(n["name"]), t)}
            if len(n["name"].strip()) > 3
            else set()
        )
        first = next((s for s in n["seen"] if s[0] in docs), None)
        if not seen & docs or not (first or n["seen"]):
            continue
        d, page, quote = first or n["seen"][0]
        section, lead, at = "", "", 0
        for k, e in enumerate(records):
            spot = (
                e["text"].find(n["name"])
                if e["document"] == d and e["page"] == page
                else -1
            )
            if spot >= 0:
                before = [
                    x.strip()
                    for x in e["text"][:spot].splitlines()
                    if x.strip().endswith(":")
                ]
                section, lead, at = (
                    " > ".join(e["section"].split(" > ")[-2:])[-90:],
                    before[-1][-160:] if before else "",
                    k * 10000 + spot,
                )
                if e["kind"] == "table" and len(e["rows"][0]) > 2:
                    lead = "columns " + " / ".join(
                        x.replace("\n", " ")[:30] for x in e["rows"][0]
                    )
                break
        value = n["props"].get("value") or ""
        text = (
            n["name"]
            + (f" = {str(value)[:100]}" if value and value != n["name"] else "")
            + f" ({n['type']}) | in: {'; '.join(sorted(subj[x] for x in seen))} | section: {section}"
            + (f" | introduced by: {lead}" if lead else "")
            + "".join(
                f" | {x}"
                for x in [
                    *near.get(key, [])[:4],
                    *([measured[key]] if key in measured else []),
                    *(f"{k}: yes" for k, v in n["props"].items() if v == "yes"),
                ]
            )
            + f" | {quote[:140]}"
        )
        out.append(
            {
                "name": n["name"],
                "documents": seen & docs,
                "text": text,
                "values": measured.get(key, ""),
                "at": (d, page, at),
            }
        )
    return sorted(out, key=lambda x: x["at"])


def fits(value: str, wanted: str) -> bool:
    """Whether a value has the wanted number and unit, e.g. 5,0 (1,0~6,2) kW fits 5.0 kW. A number in brackets is the range and does not count."""

    def split(x: str) -> tuple[list[float], str]:
        numbers = re.findall(r"\d+(?:[.,]\d+)?", x)
        unit = re.sub(r"[\d.,\s~]+", "", x).lower()
        return [float(n.replace(",", ".")) for n in numbers], unit

    (have, unit), (want, asked) = (
        split(re.sub(r"\([^()]*\d[^()]*\)", "", value)),
        split(wanted),
    )
    return bool(want) and want[0] in have and (not asked or asked in unit)


def plain(name: str, lines: list[dict]) -> str:
    """The model likes to replace a name with one from its own knowledge. Only a name that is in the lines is accepted."""
    flat = lambda x: re.sub(r"[\W_]+", "", x).lower()  # noqa: E731
    return (
        name
        if any(flat(name) in flat(x["text"]) for x in lines) or not lines
        else lines[0]["name"]
    )


def from_graph(
    o: OntologyFile,
    project: dict,
    run: Path,
    cases: list[dict],
    *,
    languages: str,
    records: list[dict],
    words: list[str],
) -> list[dict]:
    subj, graph = subject_names(run), json.loads((run / "graph.json").read_text())
    whole: dict[str, str] = defaultdict(str)
    for e in records:
        whole[e["document"]] += e["text"] + "\n"
    prompt = fill(PLAN, project, card=o.card(), languages=languages)
    word = fill("{documents}", project)
    schema = obj(
        types=many(one_of(*(t.name for t in o.usable()))),
        about=many(one_of(*sorted(set(subj.values())))),
        at_least={"type": "integer"},
        answer=one_of("things", word),
    )
    if many_things(records):
        prompt, schema = prompt + EXACT, obj(**schema["properties"], value=TEXT)
    plans = ask_all([(prompt, schema, c["text"]) for c in cases], 12)
    jobs, owner, kept = [], [], defaultdict(list)
    for i, (c, p) in enumerate(zip(cases, plans, strict=False)):
        docs = {d for d, s in subj.items() if not p["about"] or s in p["about"]}
        things = collect(
            graph,
            p["types"],
            docs,
            subj,
            records=records,
            whole=whole,
            question=c["text"],
            words=words[i],
        )
        c["plan"] = (
            f"{'+'.join(p['types'])} about {p['about'] or 'all'}, at least {p['at_least']}, {p['answer']}, {len(things)} things"
        )
        c["read"] = len(prompt)
        if "--trace" in sys.argv:
            print(
                "PLAN", c["id"], p, *[x["text"][:200] for x in things[:4]], sep="\n   "
            )
        if p.get("value") and (
            exact := [
                x
                for x in things
                if any(
                    fits(v.split(" = ")[-1], p["value"])
                    for v in x["values"].split("; ")
                )
            ]
        ):
            things = exact  # code compares the value, not the model
        hint = (
            "\nThe lines also show values of the things. If the question asks for a value, choose only the lines whose value fits."
            if any(x["values"] for x in things)
            else ""
        )
        for k in range(0, len(things), 40):
            part = things[k : k + 40]
            text = f"Question: {c['text']}\n\n" + "\n".join(
                f"{j} {x['text']}" for j, x in enumerate(part, 1)
            )
            c["read"] += 2 * len(text)
            back = part[
                ::-1
            ]  # the model overlooks lines, so it chooses twice, the second time in reverse order
            for order in (part, back):
                jobs.append(
                    (
                        fill(PICK, project),
                        obj(lines=many({"type": "integer"})),
                        f"Question: {c['text']}{hint}\n\n"
                        + "\n".join(f"{j} {x['text']}" for j, x in enumerate(order, 1)),
                    )
                )
                owner.append((i, order))
    for (i, part), a in zip(owner, ask_all(jobs, 16), strict=False):
        kept[i] += [
            part[j - 1]
            for j in a["lines"]
            if 0 < j <= len(part) and part[j - 1] not in kept[i]
        ]
    for i in kept:
        kept[i].sort(key=lambda x: x["at"])
    jobs = [
        (
            NAME,
            obj(
                things=many(obj(name=TEXT, lines=many({"type": "integer"}))),
                left_out=many({"type": "integer"}),
            ),
            f"Question: {c['text']}\n\n"
            + "\n".join(f"{j} {x['text']}" for j, x in enumerate(kept[i], 1)),
        )
        for i, c in enumerate(cases)
    ]
    out = []
    for i, (c, p, a, job) in enumerate(
        zip(cases, plans, ask_all(jobs, 12), jobs, strict=False)
    ):
        c["read"] += len(job[2])
        c["plan"] += f", chosen {len(kept[i])}"
        if "--trace" in sys.argv:
            print(
                "TRACE",
                c["id"],
                *[x["text"][:230] for x in kept[i]],
                "GROUPS",
                a["things"],
                sep="\n   ",
            )
        groups = (
            [
                (
                    plain(
                        g["name"],
                        [kept[i][j - 1] for j in g["lines"] if 0 < j <= len(kept[i])],
                    ),
                    set().union(
                        *(
                            kept[i][j - 1]["documents"]
                            for j in g["lines"]
                            if 0 < j <= len(kept[i])
                        )
                    ),
                )
                for g in a["things"]
                if g["lines"]
            ]
            if kept[i]
            else []
        )
        used = {j for g in a["things"] for j in g["lines"]} | set(a["left_out"])
        groups += [
            (x["name"], x["documents"])
            for j, x in enumerate(kept[i], 1)
            if j not in used
        ]  # lines that the model forgot
        if p["answer"] == "things":  # code counts the documents, not the model
            items = [name for name, docs in groups if len(docs) >= p["at_least"]]
        else:
            items = sorted({subj[d] for _, docs in groups for d in docs})
        out.append(
            {
                "items": items,
                "count": len(items),
                "open": p["answer"] == "things" and p["at_least"] < 2,
                "about": p["about"],
            }
        )
    return out


def score(c: dict, items: list[str]) -> tuple[float, float]:
    """Share of the expected things that were found, and share of the listed things that are right."""
    hit = sum(any(re.search(p, x) for x in items) for p in c["items"])
    good = sum(
        any(re.search(p, x) for p in [*c["items"], *c.get("also", [])]) for x in items
    )
    return hit / len(c["items"]), good / len(items) if items else 0.0


if __name__ == "__main__":
    run, o, group = Path(sys.argv[1]), load(sys.argv[2]), sys.argv[3]
    ways = (
        sys.argv[4].split(",")
        if len(sys.argv) > 4 and sys.argv[4] != "--trace"
        else ["text30", "text100", "words30", "words100", "all", "graph", "both"]
    )
    project, subj = settings(run), subject_names(run)
    cases = [c for c in read(run, "lists.yaml") if c["group"] in group]
    records = [
        e
        for e in map(json.loads, (run / "evidence.jsonl").read_text().splitlines())
        if e["use"]
    ]

    def show(e: dict) -> str:
        return (
            f"[{subj[e['document']]} S. {e['page']}] {e['section'][-80:]}: {e['text']}"
        )

    search = Search(
        [
            (
                e["document"],
                f"{subj[e['document']]} {e['section']} {e['text']}",
                show(e)[:1900],
            )
            for e in records
        ]
    )
    text = {n: [search.best(c["text"], n, each=1) for c in cases] for n in (30, 100)}
    if len(sys.argv) < 5 and sum(len(show(e)) for e in records) > 600_000:
        ways.remove("all")  # too much text for one question
    prompt = fill(
        WORDS,
        project,
        languages=" and ".join(sorted({spoken(e, project) for e in records})),
    )
    found = ask_all(
        [
            (
                prompt,
                obj(words=many(TEXT), about=many(one_of(*sorted(set(subj.values()))))),
                c["text"],
            )
            for c in cases
        ],
        12,
    )
    graph = from_graph(
        o,
        project,
        run,
        cases,
        languages=" and ".join(sorted({spoken(e, project) for e in records})),
        records=records,
        words=[" ".join(f["words"]) for f in found],
    )
    for n in (
        30,
        100,
    ):  # the same search with words and documents that the model chooses
        text[f"words{n}"] = [
            [
                x
                for x in search.best(
                    c["text"] + " " + " ".join(f["words"]), len(records), each=1
                )
                if not f["about"] or any(x.startswith(f"[{s} S.") for s in f["about"])
            ][:n]
            for c, f in zip(cases, found, strict=False)
        ]
    given = {
        "text30": text[30],
        "text100": text[100],
        "words30": text["words30"],
        "words100": text["words100"],
        "all": [[show(e) for e in records]] * len(cases),
    }
    total = {}
    for way in ways:
        if way in given:
            answers = ask_all(
                [
                    (
                        LIST,
                        obj(items=many(TEXT), count={"type": "integer"}),
                        f"Question: {c['text']}\n\nText:\n" + "\n".join(x),
                    )
                    for c, x in zip(cases, given[way], strict=False)
                ],
                4 if way == "all" else 12,
            )
            read = [sum(map(len, x)) for x in given[way]]
        else:
            answers, read = [dict(g) for g in graph], [c["read"] for c in cases]
        if way == "both":  # the text is only used to add what the graph does not have
            again = [i for i, g in enumerate(graph) if g["open"]]
            passages = {
                i: [
                    x
                    for x in search.best(cases[i]["text"], 60, each=1)
                    if not graph[i]["about"]
                    or any(x.startswith(f"[{s} S.") for s in graph[i]["about"])
                ][:30]
                for i in again
            }
            more = ask_all(
                [
                    (
                        MISSING,
                        obj(items=many(TEXT)),
                        f"Question: {cases[i]['text']}\n\nFirst list:\n"
                        + "\n".join(graph[i]["items"])
                        + "\n\nPassages:\n"
                        + "\n".join(passages[i]),
                    )
                    for i in again
                ],
                12,
            )
            for i, m in zip(again, more, strict=False):
                answers[i]["items"] = graph[i]["items"] + [
                    x for x in m["items"] if x not in graph[i]["items"]
                ]
                read[i] += sum(map(len, passages[i]))
        rows = []
        print(f"\n== {way}")
        for c, a in zip(cases, answers, strict=False):
            a = a or {"items": []}
            found, right = score(c, a["items"])
            rows.append((found, right))
            missing = [
                p for p in c["items"] if not any(re.search(p, i) for i in a["items"])
            ]
            wrong = [
                i
                for i in a["items"]
                if not any(re.search(p, i) for p in [*c["items"], *c.get("also", [])])
            ]
            print(
                f"{c['id']} {c['where'][:12]:12} found {found:4.0%} right {right:4.0%} listed {len(a['items'])} of {len(c['items'])}"
                + (f" | {c['plan']}" if way == "graph" else "")
                + (f" | missing {missing[:6]}" if missing else "")
                + (f" | wrong {[w[:40] for w in wrong[:5]]}" if wrong else "")
            )
        n = len(rows)
        total[way] = (
            f"complete {sum(f == 1 for f, _ in rows)} of {n}, complete and right {sum(f == 1 and r >= 0.9 for f, r in rows)}, found {sum(f for f, _ in rows) / n:.0%}, right {sum(r for _, r in rows) / n:.0%}, read {sorted(read)[n // 2]} characters"
        )
    print("\n" + "\n".join(f"TOTAL {w:8} {t}" for w, t in total.items()), "\n", SPENT)
