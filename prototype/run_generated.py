"""Builds the graph of a run with the generated package, from the stored records and the stored answers of the small model. Then it checks the content layer.

python run_generated.py <run folder> <ontology>"""

from __future__ import annotations

import importlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from types import ModuleType
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [
    str(HERE),
    str(HERE / "embed"),
    str(HERE.parent / "probes"),
    str(HERE.parent / "examples" / "generated"),
]
import contentgraph as content  # noqa: E402
from compile_ontology import load  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from redislite import FalkorDB  # noqa: E402
from runic.migrate.adapters.falkordb import FalkorDBAdapter  # noqa: E402
from runic.migrate.operations import GraphOperations  # noqa: E402
from runic.ogm import Repository, Session  # noqa: E402
from runic.ogm.driver.falkordb import FalkorDBDriver  # noqa: E402


def parsed(run: Path) -> list[content.ParsedDocument]:
    """The records of the reader as documents. A real reader would return this form at once."""
    docs = defaultdict(list)
    for e in map(json.loads, (run / "evidence.jsonl").read_text().splitlines()):
        if e["use"]:
            docs[e["document"], e["language"]].append(
                content.Block(
                    text=e["text"],
                    headings=e["section"].split(" > ") if e["section"] else [],
                    page=e["page"],
                    kind=e["kind"],
                    key=e["id"],
                )
            )
    by_source = defaultdict(list)
    for (source, language), blocks in docs.items():
        by_source[source].append((len(blocks), language, blocks))
    order = {
        e: i
        for i, e in enumerate(
            json.loads(line)["id"]
            for line in (run / "evidence.jsonl").read_text().splitlines()
        )
    }
    documents = []
    for s, parts in by_source.items():
        # On its own line, so ty does not take the type of the key from the field.
        blocks = sorted((b for p in parts for b in p[2]), key=lambda b: order[b.key])
        documents.append(
            content.ParsedDocument(
                source=s,
                title=s,
                language=max(parts)[1]
                if len({p[0] for p in parts}) == len(parts)
                else parts[0][1],
                blocks=blocks,
            )
        )
    return documents


def build(run: Path, ontology: Path) -> tuple[ModuleType, ModuleType, Any, list]:
    """Migration, ingestion and search, all from the generated package."""
    name = ontology.name.split(".")[0].replace("-", "_")
    package = importlib.import_module(name)
    models = importlib.import_module(f"{name}.models")
    answers = {
        x["evidence"]: x
        for x in map(json.loads, (run / "extracted-all.jsonl").read_text().splitlines())
    }
    subjects = json.loads((run / "subjects.json").read_text())
    db = FalkorDB(protocol=2)
    graph = db.select_graph(name)
    driver = FalkorDBDriver(graph, db=db)
    moves: dict = {}
    step = sorted(
        (HERE.parent / "examples" / "generated" / name / "versions").glob("*.py")
    )[-1]
    exec(compile(step.read_text(), str(step), "exec"), moves)  # noqa: S102
    moves["upgrade"](GraphOperations(FalkorDBAdapter(db, graph)))
    docs, embedder = parsed(run), LocalEmbedder()
    size = package.SPEC.content["chunk_size"]
    embedder.center(
        [
            content.GraphPipeline.embedded_text(c)
            for d in docs
            for c in content.content(d, size, subjects[d.source]["name"])["chunks"]
        ],
        [q.text for q in load(ontology).questions],
    )
    pipe = package.create(
        driver,
        embedder=embedder,
        extractor=lambda block, _: answers.get(block.key),
        subject=lambda doc: subjects[doc.source],
        model="claude-haiku-5-5",
    )
    return package, models, pipe, docs


if __name__ == "__main__":
    run, ontology = Path(sys.argv[1]), Path(sys.argv[2])
    start = time.time()
    package, models, pipe, docs = build(run, ontology)
    total, lost = Counter(), Counter()
    for d in docs:
        r = pipe.ingest(d)
        total += r.written
        lost.update(reason for reason, _ in r.left_out)
    print(
        f"{run.name}: {len(docs)} documents in {time.time() - start:.0f} s: {dict(total)}"
    )
    print("  left out and reported:", dict(lost))
    holes = pipe.check()
    print(
        "  check:",
        "no holes"
        if not any(holes.values())
        else {k: v for k, v in holes.items() if v},
    )
    one = lambda q: pipe.run(q)[0][0]  # noqa: E731
    old = json.loads((run / "graph.json").read_text())
    things, facts = (
        one("MATCH (e:Entity) RETURN count(e)"),
        one("MATCH (:Entity)-[r]->(:Entity) RETURN count(r)"),
    )
    print(
        f"  things {things} (before {len(old['nodes'])}), relations {facts} (before {len(old['edges'])}), passages {one('MATCH (c:Chunk) RETURN count(c)')}, sections {one('MATCH (c:ContentSection) RETURN count(c)')}, "
        f"deepest section {one('MATCH (c:ContentSection) RETURN max(c.level)')}, pages {one('MATCH (c:ContentPage) RETURN count(c)')}"
    )
    spread = sorted(
        r[0]
        for r in pipe.run(
            "MATCH (e:Entity)<-[m:MENTIONS]-() RETURN count(m), e.canonical_key"
        )
    )
    print(
        f"  passages of a thing: median {spread[len(spread) // 2]}, most {spread[-1]} | relations with several sources {one('MATCH (:Entity)-[r]->(:Entity) WHERE size(r.sources) > 1 RETURN count(r)')}"
    )
    with Session(pipe.driver) as s:
        count = {
            c.__name__: len(Repository(s, c).find_all(limit=100000))
            for c in models.THINGS
            if c.__name__ in package.SPEC.types
        }
        print(
            f"  read back through the generated classes: {sum(count.values())} of {things}"
        )
    print(
        "  the same documents again:",
        dict(sum((pipe.ingest(d).written for d in docs), Counter())),
    )
    raise SystemExit(any(holes.values()))
