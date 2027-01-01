"""Step 5. Load the extracted things into runic (embedded FalkorDB), then answer questions along the paths of the ontology."""

from __future__ import annotations

import json
import math
import re
import sys
import tempfile
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import OntologyFile, load  # noqa: E402
from consolidate import norm  # noqa: E402
from extract import main_type  # noqa: E402
from llm import SPENT, TEXT, ask_all, ask_every, many, obj, one_of  # noqa: E402
from project import LANGUAGE, fill, read, settings, spoken  # noqa: E402

ANSWER = """Answer the question in one or two {language} sentences. Use only the facts. If the question asks for several things, name every one that the facts show. If the facts do not contain the answer, set answer to "nicht enthalten".
source: the document and page of the fact that you used most."""


FIND = """A user asks a question about a set of {documents}. Choose where the search in the knowledge graph begins.
- question: the id of the project question that is closest to the question of the user.
- about: the {subject}s that the question is about, at most 2. Leave the list empty if the question names none and none clearly fits.
- words: 2 to 6 words to search for. Take the important words of the question, their synonyms, and the same words in the other languages of the documents. The documents are in {languages}.

Project questions:
"""


def found(
    o: OntologyFile,
    project: dict,
    cases: list[dict],
    names: list[str],
    *,
    nodes: dict,
    languages: str,
) -> list[tuple[str, list[str], list[str]]]:
    """Without help from the test: the model picks the project question and the start, and code looks for names of things in the question."""
    prompt = fill(FIND, project, languages=languages) + "\n".join(
        f"- {q.id}: {q.text}" for q in o.questions
    )
    out = ask_every(
        [
            (
                prompt,
                obj(
                    question=one_of(*(q.id for q in o.questions)),
                    about=many(one_of(*names)),
                    words=many(TEXT),
                ),
                c["text"],
            )
            for c in cases
        ],
        16,
    )
    known = sorted(
        {
            (norm(n["name"]), n["name"])
            for n in nodes.values()
            if len(norm(n["name"])) > 4
            or re.fullmatch(r"[a-z]{1,2}\d{2,3}", norm(n["name"]))
        }
    )  # E47 is short, but it is a name
    for c, a in zip(cases, out, strict=False):
        c["words"] = " ".join([c["text"], *a["words"]])
    return [
        (
            a["question"],
            a["about"][:2],
            [n for k, n in known if f" {k} " in f" {norm(c['text'])} "][:12],
        )
        for c, a in zip(cases, out, strict=False)
    ]


def near(driver: Any, start: list[str]) -> list[str]:
    """Everything one step away from the things that the question names."""
    rows = driver.execute(
        "MATCH (a:Entity)-[r]-(b:Entity) WHERE a.name IN $start RETURN a.name, type(r), b, r.description LIMIT 200",
        {"start": start},
    ).rows
    out = []
    for a, rel, b, seen in rows:
        b = getattr(b, "properties", b)
        attrs = "; ".join(
            f"{k}: {v}"
            for k, v in b.items()
            if v
            and k not in ("canonical_key", "type", "name", "description", "embedding")
        )
        out.append(
            f"{a} {rel} {b['type']} {b['name']} ({attrs[:420]}) {(seen or '').split(chr(10))[0][:220]}"
        )
    return list(dict.fromkeys(out))


class Search:
    """Plain text search (BM25). Words are cut to seven letters, so most German endings do not matter. `items` are (document, text to search, text to show)."""

    def __init__(self, items: list[tuple[str, str, Any]]):
        self.items = [(d, Counter(self.words(t)), show) for d, t, show in items]
        self.often = Counter(w for _, b, _ in self.items for w in b)
        self.mean = sum(b.total() for _, b, _ in self.items) / max(1, len(self.items))

    @staticmethod
    def words(text: str) -> list[str]:
        return [w[:7] for w in re.findall(r"\w+", text.lower()) if len(w) > 2]

    def points(self, bag: Counter, ask: set[str]) -> float:
        n = len(self.items)
        return sum(
            math.log(1 + (n - self.often[w] + 0.5) / (self.often[w] + 0.5))
            * bag[w]
            * 2.2
            / (bag[w] + 1.2 * (0.25 + 0.75 * bag.total() / self.mean))
            for w in ask
            if w in bag
        )

    def piece(self, show: str | tuple[str, str], ask: set[str]) -> str:
        """A long passage is cut. Show the part that has the most words of the question, e.g. the right row of a long table."""
        if isinstance(show, str):
            return show
        head, text = show
        if len(text) > 1800:
            parts = [""]
            for line in text.split("\n"):
                if parts[-1] and len(parts[-1]) + len(line) > 1700:
                    parts.append("")
                parts[-1] += line + "\n"
            n = len(self.items)
            found = [
                sum(
                    math.log(1 + (n - self.often[w] + 0.5) / (self.often[w] + 0.5))
                    for w in ask & set(self.words(p))
                )
                for p in parts
            ]
            if (k := found.index(max(found))) > 0:
                return f"{head}{text[:160].strip()} … {parts[k][:1640].strip()}"
        return head + text[:1800]

    def best(self, text: str, top: int, each: int = 0) -> list[str]:
        """The best hits. With `each`, every document first gets its own best hits, so that no document is left out."""
        ask = set(self.words(text))
        hits = sorted(
            ((self.points(b, ask), d, show) for d, b, show in self.items),
            key=lambda x: (-x[0], x[2] if isinstance(x[2], str) else "".join(x[2])),
        )
        hits = [(p, d, self.piece(show, ask)) for p, d, show in hits[: 20 * top]]
        hits = [h for h in hits if h[0] > 0]
        first, seen = [], Counter()
        for h in hits if each else []:
            seen[h[1]] += 1
            if seen[h[1]] <= each:
                first.append(h)
        return list(dict.fromkeys(show for _, _, show in [*first[:top], *hits]))[:top]


def under_heading(record: dict, quote: str) -> str:
    """The heading says what the passage is about."""
    head = record.get("head")
    return f"{head}: {quote}" if head and norm(head) not in norm(quote) else quote


def build(o: OntologyFile, rows: list[dict], subj: dict) -> tuple[dict, dict]:
    """Merge mentions into nodes. Things that are only unique within an owner get the owner in their key."""
    within = {t.name for t in o.usable() if t.within}
    measured = {
        t.name for t in o.usable() if any(a.name == "value" for a in t.attributes)
    }
    main = main_type(o)
    keys = {t.name: t.key for t in o.usable()}
    alias = {
        (d, norm(a)): s["name"]
        for d, s in subj.items()
        for a in [*s["aliases"], *s.get("titles", []), s["name"]]
    }
    nodes: dict[str, dict] = {}
    edges: dict[tuple, list] = {}
    votes: dict[tuple, Counter] = defaultdict(Counter)
    for x in rows:
        for e in x["entities"]:
            votes[(x["document"], norm(e["name"]))][e["type"]] += 1
    for x in rows:
        doc, product = x["document"], subj[x["document"]]["name"]
        full = lambda n, t: alias.get((doc, norm(n)), n) if t == main else n  # noqa: B023, E731  only the subject itself has these other names
        owner = {}
        for r in x[
            "relations"
        ]:  # the source of the first relation is the owner. A person who receives a benefit does not own it, but a value belongs to its source
            if r["target_type"] in measured or r["source_type"] in within | {main}:
                owner.setdefault(
                    (norm(r["target"]), r["target_type"]),
                    full(r["source"], r["source_type"]),
                )

        def key(name: str, typ: str) -> str:
            name = full(name, typ)  # noqa: B023
            scope = (
                f"{norm(owner.get((norm(name), typ), product))}/"  # noqa: B023
                if typ in within
                else ""
            )
            return f"{typ}:{scope}{norm(name)}"

        for e in x["entities"]:
            if e["type"] == "Other" or not norm(e["name"]):
                continue
            n = nodes.setdefault(
                key(e["name"], e["type"]),
                {
                    "name": full(e["name"], e["type"]),
                    "type": e["type"],
                    "props": {},
                    "seen": [],
                },
            )
            n["seen"].append([doc, x["page"], under_heading(x, e["quote"][:300])])
            more = {
                "value": e.get("value"),
                **(e.get("attributes") or {}),
                **(
                    {keys[e["type"]]: e["key"]}
                    if e.get("key") and keys[e["type"]]
                    else {}
                ),
            }
            for k, v in more.items():
                if v and v not in n["props"].get(k, ""):
                    n["props"][k] = "; ".join(filter(None, [n["props"].get(k), v]))[
                        :600
                    ]
        for r in x["relations"]:
            a, b = (
                key(r["source"], r["source_type"]),
                key(r["target"], r["target_type"]),
            )
            for k, n, t in (
                (a, r["source"], r["source_type"]),
                (b, r["target"], r["target_type"]),
            ):
                nodes.setdefault(
                    k,
                    {
                        "name": full(n, t),
                        "type": t,
                        "props": {},
                        "seen": [[doc, x["page"], under_heading(x, r["quote"][:300])]],
                    },
                )
            if a != b:
                edges.setdefault((a, r["rel_type"], b), []).append(
                    [
                        doc,
                        x["page"],
                        under_heading(x, r["quote"][:300]),
                    ]
                )
    return nodes, edges


def sources(seen: list[list]) -> str:
    return "\n".join(f"[{d} S. {p}] {q}" for d, p, q in seen[:6])


def store(o: OntologyFile, nodes: dict, edges: dict) -> tuple[Any, dict, tuple]:
    from redislite import FalkorDB
    from runic.ogm import Session
    from runic.ogm.driver.falkordb import FalkorDBDriver
    from runic.rag.config import RagSettings
    from runic.rag.ontology import Ontology
    from runic.rag.store import GraphStore

    db = FalkorDB(protocol=2)
    driver = FalkorDBDriver(db.select_graph("runewright"), db=db)
    classes = {c.__name__: c for c in o.runic_classes()}
    schema = Ontology(entity_models=list(classes.values())).schema_models()
    settings = RagSettings(
        embedding_dim=16,
        falkordb_graph="runewright",
        openai_api_key="not-used",
        cache_dir=tempfile.mkdtemp(),
    )
    GraphStore(driver, settings, schema_models=schema).bootstrap_schema()
    with Session(driver) as s:
        for k, n in nodes.items():
            allowed = {
                a.name for t in o.usable() if t.name == n["type"] for a in t.attributes
            }
            s.add(
                classes[n["type"]](
                    canonical_key=k,
                    name=n["name"],
                    type=n["type"],
                    description=sources(n["seen"]),
                    **{p: v for p, v in n["props"].items() if p in allowed},
                )
            )
        s.commit()
    for (
        (a, rel, b),
        seen,
    ) in (
        edges.items()
    ):  # typed edges are change R1 of the concept, runic only writes RELATES_TO today
        driver.execute(
            f"MATCH (a:Entity {{canonical_key: $a}}), (b:Entity {{canonical_key: $b}}) MERGE (a)-[r:{rel}]->(b) SET r.description = $seen, r.docs = $docs",
            {
                "a": a,
                "b": b,
                "seen": sources(seen),
                "docs": sorted({d for d, _, _ in seen}),
            },
        )
    return driver, classes, (db,)


def facts(
    o: OntologyFile, driver: Any, start: list[str], path: list[str], docs: list[str]
) -> list[str]:
    """Walk the path of the question from the start things. Later steps are optional, so a partial path still gives facts.
    If the path does not contain the type of the start, only relations that were read in the documents of the start count."""
    types, rels, main = path[::2], path[1::2], main_type(o)
    free = main not in types and bool(docs)
    at = types.index(main) if main in types else 0
    steps = [(k, k + 1, rels[k]) for k in range(at, len(rels))] + [
        (k + 1, k, rels[k]) for k in range(at - 1, -1, -1)
    ]  # forward, then backward
    match = [] if free else [f"MATCH (n{at}:Entity) WHERE n{at}.name IN $start"]
    for i, (a, b, rel) in enumerate(steps):
        match.append(
            f"{'OPTIONAL ' if i or not free else ''}MATCH (n{a}{':' + types[a] if free and not i else ''})-[r{i}:{rel}]-(n{b}:{types[b]})"
            + (f" WHERE any(d IN r{i}.docs WHERE d IN $docs)" if free else "")
        )
    back = [
        f"n{at}",
        *(x for i, (_, b, _) in enumerate(steps) for x in (f"n{b}", f"r{i}")),
    ]
    result = driver.execute(
        " ".join(match) + " RETURN " + ", ".join(back) + " LIMIT 1500",
        {"start": start, "docs": docs},
    )
    lines: dict[str, None] = {}
    for row in result.rows:
        cells = [getattr(c, "properties", c) for c in row]
        node = {at: cells[0]} | {
            b: cells[1 + 2 * i] for i, (_, b, _) in enumerate(steps)
        }
        for prev, it, by in [
            (None, cells[0], None),
            *(
                (node[a], node[b], cells[2 + 2 * i])
                for i, (a, b, _) in enumerate(steps)
            ),
        ]:
            if it is None:
                continue
            origin = (
                (by or it).get("description") or ""
            )  # a shared node has many sources, so the relation names the right one
            attrs = "; ".join(
                f"{k}: {v}"
                for k, v in it.items()
                if v
                and k
                not in ("canonical_key", "type", "name", "description", "embedding")
            )
            where = re.search(r"\[([\w-]+ S\. \d+)\]", origin)
            quote = re.sub(r"^\[.*?\] ", "", origin.split("\n")[0])[:250]
            lines[
                f"{(prev['name'] + ' > ') if prev else ''}{it['type']} {it['name']}"
                + (f" ({attrs[:420]})" if attrs else "")
                + (f" [{where.group(1)}: {quote}]" if where else "")
            ] = None
    return list(lines)


if __name__ == "__main__":
    folder, o = Path(sys.argv[1]), load(sys.argv[2])
    rows = [
        json.loads(x) for x in (folder / "extracted-all.jsonl").read_text().splitlines()
    ]
    subj: dict[str, dict] = json.loads((folder / "subjects.json").read_text())
    records = [
        json.loads(x) for x in (folder / "evidence.jsonl").read_text().splitlines()
    ]
    heads = {e["id"]: e["section"].split(" > ")[-1][:80] for e in records}
    for x in rows:
        x["head"] = heads.get(x["evidence"], "")
    nodes, edges = build(o, rows, subj)
    driver, classes, _keep = store(o, nodes, edges)
    from runic.ogm import Repository, Session

    with Session(driver) as s:
        count = {
            n: len(Repository(s, c).find_all(limit=100000)) for n, c in classes.items()
        }
    linked = {k for e in edges for k in (e[0], e[2])}
    print(
        "read back through the typed runic classes:",
        count,
        "sum",
        sum(count.values()),
        "of",
        len(nodes),
    )
    rel = driver.execute(
        "MATCH ()-[r]->() RETURN type(r), count(r) ORDER BY count(r) DESC", {}
    ).rows
    print(
        "edges in the graph:",
        dict(rel),
        "of",
        len(edges),
        "| nodes without any relation",
        len(set(nodes) - linked),
    )
    wrong = [r for r in rel if r[0] not in {x.name for x in o.relations}]
    bad = sum(
        (nodes[a]["type"], nodes[b]["type"])
        not in next(x.pairs for x in o.relations if x.name == r)
        for a, r, b in edges
    )
    print("edges that the ontology does not allow:", bad + len(wrong))

    cases, project = read(folder, "questions.yaml"), settings(folder)
    prompt = ANSWER.replace("{language}", LANGUAGE[project["language"]])
    paths = {q.id: q.paths for q in o.questions}
    for c in cases:  # "@reise" stands for the subject of the document whose name begins with these letters
        c["start"] = [
            n
            for x in c["start"]
            for n in (
                [v["name"] for d, v in subj.items() if d.startswith(x[1:])]
                if x.startswith("@")
                else [x]
            )
        ]
    alike = defaultdict(
        set
    )  # the same name can be written as "WFL-XXB416" and "WFL -XXB416"
    for n in nodes.values():
        alike[norm(n["name"])].add(n["name"])
    for c in cases:
        c["start"] = [
            m
            for n in c["start"]
            for m in ([n] if n in alike[norm(n)] else sorted(alike[norm(n)]) or [n])
        ]
    sets = (
        [int(x) for x in sys.argv[3].split(",")]
        if len(sys.argv) > 3
        else sorted({c["set"] for c in cases if c["set"] < 9})
    )  # set 9 has the overview questions, keep later sets unseen
    cases = [c for c in cases if c["set"] in sets]

    def walk(q: str, start: list[str]) -> list[str]:
        docs = [d for d, v in subj.items() if v["name"] in start]
        return [f for p in paths[q] for f in facts(o, driver, start, p, docs)]

    given = [list(dict.fromkeys(walk(c["question"], c["start"]))) for c in cases]
    free = found(
        o,
        project,
        cases,
        sorted({v["name"] for v in subj.values()}),
        nodes=nodes,
        languages=" and ".join(
            sorted({spoken(e, project) for e in records if e["use"]})
        ),
    )
    passages = Search(
        [
            (
                e["document"],
                f"{subj[e['document']]['name']} {e['section']} {e['text']}",
                (f"[{e['document']} S. {e['page']}] {e['section'][-80:]}: ", e["text"]),
            )
            for e in records
            if e["use"]
        ]
    )
    things = Search(
        [
            (
                d,
                f"{n['name']} {' '.join(n['props'].values())} {q}",
                f"{d}: {n['type']} {n['name']}"
                + (f" ({n['props']['value'][:120]})" if n["props"].get("value") else "")
                + f" [{d} S. {p}: {q[:200]}]",
            )
            for n in nodes.values()
            for d, p, q in n["seen"]
        ]
    )
    alone = [
        list(
            dict.fromkeys(
                things.best(c["words"], 60, each=4)
                + near(driver, names)[:150]
                + walk(q, about)
            )
        )
        for c, (q, about, names) in zip(cases, free, strict=False)
    ]
    texts = [passages.best(c["words"], 8) for c in cases]

    def named(t: str) -> str:
        """The name of the thing says more than the name of the file."""
        files = "|".join(map(re.escape, sorted(subj, key=len, reverse=True)))
        return re.sub(files, lambda m: subj[m[0]]["name"], t)

    for title, lists in (
        (
            ("start given", given),
            ("start found by the model", alone),
            (
                "text search only, 30 passages",
                [passages.best(c["words"], 30, each=1) for c in cases],
            ),
            (
                "graph and text search",
                [[*t, *f] for t, f in zip(texts, alone, strict=False)],
            ),
        )
        if cases
        else ()
    ):
        answers = ask_all(
            [
                (
                    prompt,
                    obj(answer=TEXT, source=TEXT),
                    f"Frage: {c['text']}\n\nFakten:\n" + named("\n".join(f[:900])),
                )
                for c, f in zip(cases, lists, strict=False)
            ],
            16,
        )
        right, done = 0, []
        print(f"\n== {title}")
        for c, f, a, (q, about, _) in zip(cases, lists, answers, free, strict=False):
            a = a or {"answer": "no answer from the model", "source": ""}
            ok = "nicht enthalten" not in a["answer"].lower()[:40] and all(
                re.search(p, a["answer"], re.I) for p in c["expect"]
            )
            right += ok
            done.append((c, ok))
            infacts = all(
                any(re.search(p, named(x), re.I) for x in f) for p in c["expect"]
            )
            chosen = f" chose {q} {about}" if lists is alone else ""
            print(
                f"{'RIGHT' if ok else 'WRONG'} {c['question']}{chosen} facts {len(f)}{'' if infacts else ' (answer not in facts)'} | {c['text']}\n      {a['answer'][:330]} [{a['source'][:40]}]"
            )
        print(
            {
                f"set {n}": f"{sum(r for c, r in done if c['set'] == n)} of {sum(c['set'] == n for c, _ in done)}"
                for n in sets
            }
        )
        print(
            f"{right} of {len(cases)} questions answered correctly, {title}, input of {sorted(len('\n'.join(f[:900])) for f in lists)[len(lists) // 2]} characters (median);",
            SPENT,
        )
    (folder / "graph.json").write_text(
        json.dumps(
            {"nodes": nodes, "edges": [[*k, v] for k, v in edges.items()]},
            ensure_ascii=False,
        )
    )
