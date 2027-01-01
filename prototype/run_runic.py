"""Runs a document set through runic itself, with the stored records and the stored answers of the small model. New model calls are only made for questions, and they go through the signed-in `claude` command.

PYTHONPATH=<folder of runic> python run_runic.py <run folder> <ontology> build|answers|lists [first n questions]"""

from __future__ import annotations

import atexit
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / "embed"), str(HERE.parent / "probes")]
os.environ.pop("OPENAI_API_KEY", None)  # nothing here may call another provider
import llm  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from extract import many_things  # noqa: E402
from lists import score  # noqa: E402
from project import read, settings  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from pydantic_ai import models  # noqa: E402
from redislite import FalkorDB  # noqa: E402
from runic.ogm.driver.falkordb import FalkorDBDriver  # noqa: E402
from runic.rag import (  # noqa: E402
    Answer,
    Block,
    BlockChunker,
    ExtractedEntity,
    ExtractedRelation,
    Extraction,
    GraphRAG,
    Ontology,
    OntologyQuestions,
    ParsedDocument,
    RagSettings,
    Subject,
)
from runic.rag.adapters import synthesis  # noqa: E402
from runic.rag.domain import RetrievalContext  # noqa: E402
from runic.rag.facts import flat  # noqa: E402
from runic.rag.services.ingestion import _embedded  # noqa: E402

models.ALLOW_MODEL_REQUESTS = False  # only llm.py asks a model
GATE = threading.Semaphore(
    int(os.environ.get("WORKERS", "6"))
)  # at most this many model calls at the same time


def ask(prompt: str, schema: dict, text: str) -> dict:
    with GATE:
        answer = llm.ask(prompt, schema, text)
    if answer is None:
        raise RuntimeError(f"the model gave no answer: {llm.WHY[-1:]}")
    return answer


class Questions(OntologyQuestions):
    def _ask(
        self, output_type: type[BaseModel], instructions: str, prompt: str
    ) -> BaseModel:
        return output_type.model_validate(
            ask(instructions, output_type.model_json_schema(), prompt)
        )


class Writer(synthesis.PydanticAISynthesizer):
    """The prompt of runic, sent through the `claude` command."""

    def synthesize(self, query: str, context: RetrievalContext) -> Answer:
        text = ask(
            synthesis._SYSTEM_PROMPT,  # noqa: SLF001
            llm.obj(answer=llm.TEXT),
            self._build_prompt(query, context),
        )["answer"]
        return Answer(
            text=text, citations=self._citations_for(context), context=context
        )


class Stored:
    """The stored answers, given to the chunks that runic cuts."""

    fingerprint = "stored"

    def __init__(
        self,
        run: Path,
        spec: Any,
        docs: list[ParsedDocument],
        keys: dict[str, list[str]],
    ) -> None:
        answers = {
            x["evidence"]: x
            for x in map(
                json.loads, (run / "extracted-all.jsonl").read_text().splitlines()
            )
        }
        key_of = {t.name: t.key for t in spec.usable_types()}
        chunker = BlockChunker(size=spec.content.chunk_size)
        self.chunks: dict[str, Extraction] = {}
        for d in docs:
            chunks = iter(chunker.split_document(d))
            for block, key in zip(d.blocks, keys[d.source], strict=False):
                parts = [next(chunks) for _ in chunker._cut(block)]  # noqa: SLF001
                a = answers.get(key) or {"entities": [], "relations": []}
                texts = [flat(" ".join([*p.headings, p.text])) for p in parts]
                for p in parts:
                    self.chunks[p.id] = Extraction()
                for e in a["entities"]:
                    n, quote = self.place(e["quote"], texts)
                    values = {
                        "value": e.get("value"),
                        **(e.get("attributes") or {}),
                    } | (
                        {key_of[e["type"]]: e.get("key")}
                        if key_of.get(e["type"])
                        else {}
                    )
                    self.chunks[parts[n].id].entities.append(
                        ExtractedEntity(
                            name=e["name"],
                            type=e["type"],
                            quote=quote,
                            attributes={k: v for k, v in values.items() if v},
                        )
                    )
                for r in a["relations"]:
                    n, quote = self.place(r["quote"], texts)
                    self.chunks[parts[n].id].relations.append(
                        ExtractedRelation(
                            source=r["source"],
                            source_type=r["source_type"],
                            target=r["target"],
                            target_type=r["target_type"],
                            rel_type=r["rel_type"],
                            quote=quote,
                        )
                    )

    @staticmethod
    def place(quote: str, texts: list[str]) -> tuple[int, str]:
        """The part of a block with the quote. The prototype joins the cells of a table row, so such a quote is found by its cells and its longest cell is the quote."""
        for n, t in enumerate(texts):
            if flat(quote) in t:
                return n, quote
        cells = [c for c in re.split(r" \| |\n", quote) if flat(c)]
        n = max(
            range(len(texts)), key=lambda n: sum(flat(c) in texts[n] for c in cells)
        )
        return n, max((c for c in cells if flat(c) in texts[n]), key=len, default=quote)

    def extract(self, chunk: Any, *, entity_types: object) -> Extraction:  # noqa: ARG002  the port of runic has this argument
        return self.chunks[chunk.id]

    def extract_about(self, chunk: Any, subject: Subject) -> Extraction:  # noqa: ARG002  the port of runic has this argument
        return self.chunks[chunk.id]


class Vectors(LocalEmbedder):
    @property
    def dimension(self) -> int:
        return self.size


def documents(
    run: Path,
) -> tuple[list[ParsedDocument], dict[str, list[str]], dict[str, Subject]]:
    records = [
        e
        for e in map(json.loads, (run / "evidence.jsonl").read_text().splitlines())
        if e["use"]
    ]
    names, several = (
        json.loads((run / "subjects.json").read_text()),
        many_things(records) | set(settings(run).get("several") or []),
    )
    docs, keys = [], {}
    for source in dict.fromkeys(e["document"] for e in records):
        own = [e for e in records if e["document"] == source]
        keys[source] = [e["id"] for e in own]
        blocks = [
            Block(
                text=e["text"],
                headings=tuple(e["section"].split(" > ")) if e["section"] else (),
                page=e["page"],
                kind=e["kind"],
            )
            for e in own
        ]
        docs.append(
            ParsedDocument(
                source=source,
                title=names[source]["name"],
                language=Counter(e["language"] for e in own).most_common(1)[0][0],
                blocks=blocks,
            )
        )
    return (
        docs,
        keys,
        {
            s: Subject(
                name=n["name"],
                aliases=tuple(dict.fromkeys([*n["aliases"], *n.get("titles", [])])),
                many=s in several,
            )
            for s, n in names.items()
        },
    )


def build(
    run: Path, ontology: Path
) -> tuple[GraphRAG, list[ParsedDocument], FalkorDBDriver, tuple[FalkorDB, Path, Path]]:
    spec = Ontology.from_file(ontology).spec
    assert spec is not None, "an ontology from a file has its spec"
    docs, keys, subjects = documents(run)
    store = Path(
        tempfile.mkdtemp(prefix=f"vectors-{run.name}-")
    )  # one copy for each run, because the file is written as a whole
    known = (
        Path(os.environ.get("VECTORS", str(HERE / "runs" / "cache")))
        / f"{run.name}-contextual.npz"
    )
    shutil.copy(
        known if known.exists() else HERE / "runs" / "cache" / "vectors-contextual.npz",
        store / "vectors-contextual.npz",
    )
    vectors, chunker = Vectors(store=store), BlockChunker(size=spec.content.chunk_size)
    vectors.center(
        [_embedded(c) for d in docs for c in chunker.split_document(d)],
        [q.text for q in spec.questions],
    )
    db = FalkorDB(protocol=2)
    # redislite leaves the database running if more than one connection is open, as after the thread pool below.
    atexit.register(lambda: db.client.shutdown(nosave=True, now=True, force=True))
    driver = FalkorDBDriver(db.select_graph("runic"), db=db)
    options = RagSettings(
        embedding_dim=vectors.size, backend="falkordb", cache_dir=str(store / "cache")
    )
    rag = GraphRAG.with_defaults(
        driver,
        settings=options,
        ontology=Ontology.from_file(ontology),
        extractor=Stored(run, spec, docs, keys),
        embedder=vectors,
        synthesizer=Writer(options),
        questions=Questions(options, spec),
        subject_of=lambda d: subjects[d.source],
    )
    rag.bootstrap_schema()
    # The caller holds the database, because it stops when nobody does.
    return rag, docs, driver, (db, store, known)


def right(c: dict, text: str) -> bool:
    return "nicht enthalten" not in text.lower()[:40] and all(
        re.search(p, text, re.I) for p in c["expect"]
    )


if __name__ == "__main__":
    run, ontology, what = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    first = int(sys.argv[4]) if len(sys.argv) > 4 else None
    start = time.time()
    rag, docs, driver, (_db, store, known) = build(run, ontology)
    reports = [rag.ingest_parsed(d) for d in docs]
    shutil.copy(
        store / "vectors-contextual.npz", known
    ) if "VECTORS" in os.environ else None
    one = lambda q: driver.execute(q, {}).rows[0][0]  # noqa: E731
    old, count = (
        json.loads((run / "graph.json").read_text()),
        {
            "nodes": one("MATCH (n) RETURN count(n)"),
            "edges": one("MATCH ()-[r]->() RETURN count(r)"),
        },
    )
    print(
        f"{run.name}: {len(docs)} documents in {time.time() - start:.0f} s, chunks {sum(r.chunks for r in reports)}, things {one('MATCH (e:Entity) RETURN count(e)')} (before {len(old['nodes'])}), "
        f"relations {one('MATCH (:Entity)-[r]->(:Entity) RETURN count(r)')} (before {len(old['edges'])}), gaps {rag.find_gaps() or 'none'}",
        flush=True,
    )
    if what == "build":
        print(
            "  left out:", dict(Counter(x.reason for r in reports for x in r.left_out))
        )
        again = [rag.ingest_parsed(d) for d in docs]
        after = {
            "nodes": one("MATCH (n) RETURN count(n)"),
            "edges": one("MATCH ()-[r]->() RETURN count(r)"),
        }
        print(
            f"  second time: {'nothing changed' if after == count else (count, after)}, {len(again)} documents"
        )
    elif what == "answers":
        cases = (
            read(run, "questions.yaml")[
                :: max(1, len(read(run, "questions.yaml")) // first)
            ]
            if first
            else read(run, "questions.yaml")
        )

        def one_question(c: dict) -> dict:
            plan = rag._retrieval._plan(c["text"], "auto")  # noqa: SLF001
            a = rag.query(c["text"])
            assert plan is not None
            assert a.context is not None
            seen = " ".join(
                [
                    *(x.text for x in a.context.chunks),
                    *(
                        f"{r.source_name} {r.target_name} {r.target_value}"
                        for r in a.context.relations
                    ),
                    *(f"{e.name} {e.attributes}" for e in a.context.entities),
                ]
            )
            return {
                "set": c.get("set"),
                "text": c["text"],
                "kind": plan.kind,
                "items": None if a.items is None else len(a.items),
                "types": plan.types,
                "relations": plan.relations,
                "right": right(c, a.text),
                "in_context": right(c, seen),
                "chars": len(seen),
                "answer": a.text,
                "expect": c["expect"],
            }

        with ThreadPoolExecutor(12) as pool:
            out = list(pool.map(one_question, cases))
        (run / "runic-answers.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=1)
        )
        for name, rows in {
            "all": out,
            "facts": [x for x in out if x["items"] is None],
            "lists": [x for x in out if x["items"] is not None],
            "normal": [x for x in out if (x["set"] or 0) < 9],
            "overview": [x for x in out if (x["set"] or 0) >= 9],
        }.items():
            print(
                f"  {name}: right {sum(x['right'] for x in rows)} of {len(rows)}, in the context {sum(x['in_context'] for x in rows)}, mean length {sum(x['chars'] for x in rows) // max(1, len(rows))}"
            )
    else:
        cases = read(run, "lists.yaml")[:first]
        with ThreadPoolExecutor(12) as pool:
            answers = list(pool.map(lambda c: rag.query(c["text"], mode="list"), cases))
        rows: list[dict[str, Any]] = []
        for c, a in zip(cases, answers, strict=False):
            items = [i.name for i in a.items or []]
            found, good = score(c, items)
            doubtful = [i.name for i in a.doubtful]
            rows.append(
                {
                    "id": c["id"],
                    "found": found,
                    "good": good,
                    "found_with_doubtful": score(c, [*items, *doubtful])[0],
                    "items": items,
                    "doubtful": doubtful,
                    "count": a.items is not None
                    and a.text.startswith(str(len(items)) + "\n"),
                }
            )
            missing, wrong = (
                [p for p in c["items"] if not any(re.search(p, i) for i in items)],
                [
                    i
                    for i in items
                    if not any(
                        re.search(p, i) for p in [*c["items"], *c.get("also", [])]
                    )
                ],
            )
            print(
                f"  {c['id']} found {found:4.0%} right {good:4.0%} listed {len(items)} of {len(c['items'])}"
                + (f" | missing {missing[:5]}" if missing else "")
                + (f" | wrong {[w[:40] for w in wrong[:5]]}" if wrong else "")
                + (
                    f" | not certain {[d[:40] for d in doubtful[:6]]}"
                    if doubtful
                    else ""
                )
            )
        (run / "runic-lists.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=1)
        )
        print(
            f"  complete {sum(r['found'] == 1 for r in rows)} of {len(rows)}, complete together with the doubtful entries {sum(r['found_with_doubtful'] == 1 for r in rows)}, complete with at most 10% wrong {sum(r['found'] == 1 and r['good'] >= 0.9 for r in rows)}, count equals the lines {sum(r['count'] for r in rows)}"
        )
    print(f"  {time.time() - start:.0f} s, model: {llm.SPENT}")
