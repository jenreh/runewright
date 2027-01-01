"""What does runic 0.8.0 find for the test questions? Uses runic itself with an embedded FalkorDB and the stored records. No model is called.

python runic_retrieval.py <run folder> <ontology>

A question counts as found if the texts that runic returns contain every expected part of the answer."""

from __future__ import annotations

import json
import logging
import math
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from pathlib import Path

sys.path[:0] = [
    str(Path(__file__).parent),
    str(Path(__file__).parent.parent / "prototype"),
]
from compile_ontology import load  # noqa: E402
from load import Search, main_type, norm  # noqa: E402
from project import read  # noqa: E402
from redislite import FalkorDB  # noqa: E402
from runic.ogm.driver.falkordb import FalkorDBDriver  # noqa: E402
from runic.rag.adapters.reranking import RRFReranker  # noqa: E402
from runic.rag.adapters.resolution import TwoStageResolver  # noqa: E402
from runic.rag.adapters.retrieval import FulltextRetriever  # noqa: E402
from runic.rag.config import RagSettings  # noqa: E402
from runic.rag.domain import Answer, ChunkHit, ExtractedEntity, RetrievalContext  # noqa: E402
from runic.rag.models import Chunk  # noqa: E402
from runic.rag.services.retrieval import RetrievalService  # noqa: E402
from runic.rag.store import GraphStore  # noqa: E402

Find = Callable[[str, int], list[str]]  # question and number of passages
Change = Callable[[str], str]  # changes the question before the search
GERMAN = [
    "aber",
    "als",
    "am",
    "an",
    "auch",
    "auf",
    "aus",
    "bei",
    "bis",
    "das",
    "dass",
    "dem",
    "den",
    "der",
    "des",
    "die",
    "durch",
    "ein",
    "eine",
    "einem",
    "einen",
    "einer",
    "eines",
    "er",
    "es",
    "für",
    "hat",
    "haben",
    "ich",
    "im",
    "in",
    "ist",
    "kann",
    "mit",
    "muss",
    "nach",
    "nicht",
    "oder",
    "sich",
    "sie",
    "sind",
    "und",
    "vom",
    "von",
    "vor",
    "was",
    "welche",
    "welchem",
    "welchen",
    "welcher",
    "welches",
    "wenn",
    "wer",
    "werden",
    "wie",
    "wird",
    "wo",
    "wofür",
    "zu",
    "zum",
    "zur",
]

logging.getLogger("runic").setLevel(
    logging.CRITICAL
)  # runic logs each failed search in full
run, o = Path(sys.argv[1]), load(sys.argv[2])
records = [
    e
    for e in map(json.loads, (run / "evidence.jsonl").read_text().splitlines())
    if e["use"]
]
graph = json.loads((run / "graph.json").read_text())
cases = read(run, "questions.yaml")
db = FalkorDB(protocol=2)


def new_store(name: str) -> tuple[GraphStore, FalkorDBDriver]:
    driver = FalkorDBDriver(db.select_graph(name), db=db)
    store = GraphStore(
        driver,
        RagSettings(
            embedding_dim=16,
            falkordb_graph=name,
            openai_api_key="not-used",
            cache_dir=tempfile.mkdtemp(),
        ),
    )
    store.bootstrap_schema()
    return store, driver


store, driver = new_store("today")
texts, order = {}, Counter()
began = time.time()
with store.writer() as w:
    for e in records:
        order[e["document"]] += 1
        texts[e["id"]] = f"{e['section']}\n{e['text']}"
        w.add_chunk(
            Chunk(
                id=e["id"],
                text=texts[e["id"]],
                source=e["document"],
                seq=order[e["document"]],
            )
        )
    pages = defaultdict(list)
    for e in records:
        pages[e["document"], e["page"]].append(e["id"])
    for k, n in graph["nodes"].items():
        w.upsert_entity(
            k, n["name"], n["type"], " ".join(s[2] for s in n["seen"][:3])[:600], None
        )
        for c in {
            c for d, p, *_ in n["seen"] for c in pages[d, p] if n["name"] in texts[c]
        }:
            w.mention(c, k)
    for a, rel, b, seen in graph["edges"]:
        w.relate(a, rel, b, seen[0][2], 1.0, source_chunk=str(seen[0][:2]))
print(
    f"{run.name}: {len(records)} passages, {len(graph['nodes'])} things, {len(graph['edges'])} relations written by runic in {time.time() - began:.0f} s"
)


def holds(c: dict, found: list[str]) -> bool:
    return all(re.search(p, "\n".join(found)) for p in c["expect"])


def words(q: str, stop: Sequence[str] = ()) -> str:
    return "|".join(
        dict.fromkeys(
            w for w in re.findall(r"\w+", q.lower()) if len(w) > 1 and w not in stop
        )
    )


def tally(name: str, search: Find) -> None:
    rows, empty, failed, ranks = Counter(), 0, 0, []
    for c in cases:
        try:
            for k in (10, 30):
                got = search(c["text"], k)
                rows[k] += holds(c, got)
            empty += not got
        except Exception as exc:  # noqa: BLE001
            failed += 1
            ranks.append(str(exc)[:90])
    print(
        f"{name:66} {rows[10]:3} with 10, {rows[30]:3} with 30 of {len(cases)} | nothing found {empty}, error {failed}"
        + (f" e.g. {ranks[0]}" if ranks else "")
    )


def full(store: GraphStore, change: Change = str) -> Find:
    return lambda q, k: [
        texts[h.key]
        for h in store.fulltext_search(label="Chunk", prop="text", query=change(q), k=k)
    ]


def ranked(drv: FalkorDBDriver, change: Change, extra: str = "") -> Find:
    """The same search, but the hits are sorted by their score before they are cut."""
    return lambda q, k: [
        texts[r[0]]
        for r in drv.execute(
            f"CALL db.idx.fulltext.queryNodes('Chunk', $q) YIELD node, score RETURN node.id, score ORDER BY score DESC LIMIT {k}",
            {"q": change(q)},
        ).rows
    ]


def begins(q: str) -> str:
    """Words are cut to seven letters and may continue, so that most endings and many compound words match."""
    return "|".join(
        dict.fromkeys(
            f"{w[:7]}*" if len(w) > 7 else w
            for w in re.findall(r"\w+", q.lower())
            if len(w) > 2 and w not in GERMAN
        )
    )


def again(drv: FalkorDBDriver, change: Change, many: int) -> Find:
    """The database finds many passages, then BM25 in Python sorts them. The word counts come only from the passages that were found."""
    first = ranked(drv, change)

    def search(q: str, k: int) -> list[str]:
        got = first(q, many)
        return Search([("", x, x) for x in got]).best(q, k) if got else []

    return search


def fused(q: str, k: int) -> list[str]:
    """Passages from the word search and passages of the things that were found, joined by rank as in runic (RRF)."""
    points: defaultdict[str, float] = defaultdict(float)
    for found in (
        again(driver_de, lambda q: words(q, GERMAN), 200)(q, 60),
        [x.split("\n", 1)[1] for x in by_fit(q, 60)],
    ):
        for i, x in enumerate(found):
            points[x] += 1 / (61 + i)
    return sorted(points, key=points.__getitem__, reverse=True)[:k]


class PassageRetriever:
    """Change R15 as a retriever of a project. It works with runic 0.8.0 without a change in runic."""

    def __init__(self, drv: FalkorDBDriver):
        self.driver = drv

    def retrieve(self, query: str, *, top_k: int) -> RetrievalContext:
        cypher = "CALL db.idx.fulltext.queryNodes('Chunk', $q) YIELD node, score RETURN node.id, node.text, node.source ORDER BY score DESC LIMIT 200"
        rows = self.driver.execute(cypher, {"q": words(query, GERMAN)}).rows
        best = (
            Search(
                [(source, text, f"{key}\n{text}") for key, text, source in rows]
            ).best(query, top_k)
            if rows
            else []
        )
        where = {key: source for key, _, source in rows}
        hits = [
            ChunkHit(
                id=x.split("\n", 1)[0],
                text=x.split("\n", 1)[1],
                source=where[x.split("\n", 1)[0]],
                score=1 / (i + 1),
            )
            for i, x in enumerate(best)
        ]
        return RetrievalContext(query=query, chunks=hits)


class NoAnswer:
    """Stands for the model that writes the answer. Only the context counts here."""

    def synthesize(self, query: str, context: RetrievalContext) -> Answer:  # noqa: ARG002  the port of runic has this argument
        return Answer(text="", citations=[], context=context)


def inside_runic(q: str, k: int) -> list[str]:
    service = RetrievalService(
        store=store,
        retrievers={"fulltext": PassageRetriever(driver)},
        reranker=RRFReranker(),
        synthesizer=NoAnswer(),
        embedder=None,  # ty: ignore[invalid-argument-type]  # the probe has no vectors
        settings=store._settings.model_copy(update={"top_k": k}),  # noqa: SLF001
    )
    found = service.query(q, mode="hybrid").context
    assert found is not None
    return [c.text for c in found.chunks]


def context(q: str, k: int) -> list[str]:
    got = FulltextRetriever(store, store._settings).retrieve(q, top_k=k)  # noqa: SLF001
    return [c.text for c in got.chunks] + [
        f"{e.name} {e.description}" for e in got.entities
    ]


def by_order(q: str, k: int) -> list[str]:
    keys = [
        h.key
        for h in store.fulltext_search(
            label="Entity", prop="name", query=words(q, GERMAN), k=k
        )
    ]
    return [c.text for c in store.chunks_for_entities(keys, limit=k)]


def by_fit(q: str, k: int) -> list[str]:
    keys = [
        h.key
        for h in store.fulltext_search(
            label="Entity", prop="name", query=words(q, GERMAN), k=k
        )
    ]
    near = {c.id for c in store.chunks_for_entities(keys, limit=10_000)}
    return [
        show for show in plain.best(q, len(records)) if show.split("\n", 1)[0] in near
    ][:k]


german, driver_de = new_store("german")
driver_de.execute("DROP FULLTEXT INDEX FOR (n:Chunk) ON (n.text)", {})
driver_de.execute(
    "CREATE FULLTEXT INDEX FOR (n:Chunk) ON (n.text) OPTIONS {language: 'german', stopwords: ["
    + ", ".join(f"'{w}'" for w in GERMAN)
    + "]}",
    {},
)
with german.writer() as w:
    for e in records:
        w.add_chunk(Chunk(id=e["id"], text=texts[e["id"]], source=e["document"], seq=0))
plain = Search(
    [(e["document"], texts[e["id"]], f"{e['id']}\n{texts[e['id']]}") for e in records]
)

tally("today: full text retriever, things and their passages", context)
tally("things found with any word, passages in the present order", by_order)
tally("things found with any word, passages by fit", by_fit)
tally("passages, question sent as it is", full(store))
tally("passages, any word may match", full(store, words))
tally(
    "passages, any word, German index and stop words",
    full(german, lambda q: words(q, GERMAN)),
)
tally("passages, any word, sorted by score", ranked(driver, words))
tally(
    "passages, any word, German index, sorted by score",
    ranked(driver_de, lambda q: words(q, GERMAN)),
)
tally("passages, beginnings of words, sorted by score", ranked(driver, begins))
tally(
    "passages, beginnings of words, German index, sorted by score",
    ranked(driver_de, begins),
)
for many in (50, 200):
    tally(
        f"passages, any word, German index, best {many} sorted again with BM25",
        again(driver_de, lambda q: words(q, GERMAN), many),
    )
tally(
    "passages, any word, normal index, best 200 sorted again with BM25",
    again(driver, lambda q: words(q, GERMAN), 200),
)
tally("the same as a retriever inside runic, mode hybrid", inside_runic)
tally("passages from the word search and from the things, joined", fused)
tally("passages, word search of the prototype", plain.best)

# What gets lost when runic writes
lost = sum(len({tuple(s[:2]) for s in seen}) > 1 for *_, seen in graph["edges"])
print(
    f"relations with more than one source, of which runic keeps one: {lost} of {len(graph['edges'])}"
)
types = defaultdict(set)
for x in map(json.loads, (run / "extracted-all.jsonl").read_text().splitlines()):
    for n in x["entities"]:
        types[x["document"], n["name"]].add(n["type"])
print(
    f"names with two or more types in one document, which runic gives one key: {sum(len(t) > 1 for t in types.values())} of {len(types)}"
)
paths = [p for q in o.questions for p in q.paths]
back = sum(main_type(o) in p[2::2] for p in paths)
print(
    f"question paths that must be followed against the direction of a relation when the search starts at a {main_type(o)}: {back} of {len(paths)}"
)

# How many relations does the present expansion return, and how many of them have a type that the question needs?
key_of = defaultdict(list)
for k, n in graph["nodes"].items():
    key_of[norm(n["name"])].append(k)
subjects = json.loads((run / "subjects.json").read_text())
wanted = {q.id: {r for p in q.paths for r in p[1::2]} for q in o.questions}
sizes, useful = [], []
for c in cases:
    names = [
        n
        for s in c["start"]
        for n in (
            [v["name"] for d, v in subjects.items() if d.startswith(s[1:])]
            if s.startswith("@")
            else [s]
        )
    ]
    keys = [k for n in names for k in key_of[norm(n)]]
    if keys:
        found = store.expand(keys, max_hops=2)[1]
        sizes.append(len(found))
        useful.append(sum(r.rel_type in wanted.get(c["question"], ()) for r in found))
sizes_sorted = sorted(sizes)
print(
    f"relations from the present expansion with 2 steps, for {len(sizes)} questions with a given start: median {sizes_sorted[len(sizes) // 2]}, largest {sizes_sorted[-1]}, more than 100 for {sum(s > 100 for s in sizes)}; share with a needed type {sum(useful) / max(1, sum(sizes)):.0%}"
)

# The limit for joining two names is compared with (1 + cosine) / 2
with store.writer() as w:
    w.upsert_entity("device:a", "A", "Test", "", [1.0] + [0.0] * 15)
for cosine in (0.80, 0.83, 0.85, 0.90):
    vec = [cosine, math.sqrt(1 - cosine**2)] + [0.0] * 14
    print(
        f"cosine {cosine}: joined with A = {TwoStageResolver(store._settings).find_duplicate(ExtractedEntity(name='B', type='Test'), vec, store) is not None}"  # noqa: SLF001
    )


# Names of things with the same type that differ in one letter or digit. A search by similarity can join them.
def one_apart(a: str, b: str) -> bool:
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    i = next(
        (i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y),
        min(len(a), len(b)),
    )
    return a[i + 1 :] == b[i + 1 :] or a[i:] == b[i + 1 :] or a[i + 1 :] == b[i:]


coded = defaultdict(list)
for n in graph["nodes"].values():
    if (
        re.search(r"\d", n["name"])
        and re.search(r"[A-Za-z]", n["name"])
        and not n["props"].get("value")
    ):
        coded[n["type"]].append(n["name"].lower())
near = sum(
    any(one_apart(a, b) for b in names) for names in coded.values() for a in names
)
print(
    f"names with letters and digits: {sum(map(len, coded.values()))}, of these {near} have a different name of the same type that differs in one character"
)

for file in ("questions.yaml", "lists.yaml"):
    asked = read(run, file)
    print(
        f"{file}: mode auto sends {sum(RetrievalService._is_local_query(c['text']) for c in asked)} of {len(asked)} questions only to the vector search"  # noqa: SLF001
    )
print("searches with signs:", end=" ")
for q in ("SRK50ZS-WF", "UE410-SD: LED blinkt", "IP 65/67", "§19l WHG"):
    try:
        print(
            f"{q!r} {len(store.fulltext_search(label='Chunk', prop='text', query=q, k=5))} hits,",
            end=" ",
        )
    except Exception:  # noqa: BLE001
        print(f"{q!r} error,", end=" ")
print()
