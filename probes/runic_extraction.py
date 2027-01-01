"""Does the extraction inside runic apply an ontology as well as the prompt of the first test? The same ten invented sentences, three runs.

runic builds the prompt and the output format, checks the answers and writes the graph. Only the call itself goes through the signed-in `claude` command. About 30 short calls (about $0.03 at list price).
    cd prototype && PYTHONPATH=<folder of runic> .venv/bin/python ../probes/runic_extraction.py
"""

import os
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import llm
from pydantic import BaseModel
from redislite import FalkorDB
from runic.ogm.driver.falkordb import FalkorDBDriver
from runic.rag import Block, GraphRAG, Ontology, ParsedDocument, RagSettings, Subject
from runic.rag.adapters import OntologyExtractor
from runic.rag.ontology_file import load_ontology
from small_model import ALIAS, RUNS, TEXT

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "prototype")]

runic_file = sys.modules["runic.rag"].__file__
assert runic_file is not None
os.environ.setdefault("RUNIC", str(Path(runic_file).parents[2]))

FILE = HERE.parent / "examples/pump-station.ontology.yaml"


class NoMeaning:
    """Vectors without a meaning, because this test does not search."""

    dimension = 4

    def embed(self, text: str) -> list[float]:
        return [1.0, float(len(text)), float(sum(map(ord, text)) % 97), 1.0]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


class Model:
    """Stands in for the agent of Pydantic AI."""

    def __init__(self, run: int):
        self.run, self.answers = run, []

    def run_sync(
        self,
        prompt: str,
        *,
        output_type: type[BaseModel],
        instructions: str,
        message_history: object = None,  # noqa: ARG002  runic passes it by name
    ) -> SimpleNamespace:
        # The number of the run keeps the stored answers of the runs apart.
        out = llm.ask(
            instructions + "\n" * self.run, output_type.model_json_schema(), prompt
        )
        if out is None:
            raise RuntimeError(f"no answer: {llm.WHY[-1:]}")
        self.answers.append((prompt, out))
        return SimpleNamespace(
            output=output_type.model_validate(out), all_messages=list
        )


def one(run: int) -> None:
    spec, folder = load_ontology(FILE), tempfile.mkdtemp()
    settings = RagSettings(
        backend="falkordb", embedding_dim=4, cache_dir=folder, openai_api_key="unused"
    )
    model = Model(run)
    db = FalkorDB(protocol=2)
    driver = FalkorDBDriver(db.select_graph(f"run{run}"), db=db)
    rag = GraphRAG.with_defaults(
        driver,
        settings=settings,
        ontology=Ontology.from_spec(spec),
        embedder=NoMeaning(),
        # A stand-in with the part of an Agent that runic calls.
        extractor=OntologyExtractor(settings, spec, agent=model),  # ty: ignore[invalid-argument-type]
    )
    rag.bootstrap_schema()
    document = ParsedDocument(
        source="station.md", title="Pump station", blocks=[Block(text=t) for t in TEXT]
    )
    report = rag.ingest_parsed(
        document, subject=Subject(name="Pump station", many=True)
    )
    pairs = {r.name: {tuple(p) for p in r.pairs} for r in spec.usable_relations()}
    parents = {t.name: spec.labels_of(t.name) for t in spec.usable_types()}
    types, names, total, allowed, quotes, exact = (
        defaultdict(Counter),
        set(),
        0,
        0,
        0,
        0,
    )
    for prompt, out in model.answers:
        found = {e["name"]: e["type"] for e in out["entities"]}
        for name, kind in found.items():
            if key := ALIAS.get(name.lower().strip()):
                types[key][kind] += 1
        for r in out["relations"]:
            names.add(r["rel_type"])
            total += 1
            ends = [
                parents.get(found.get(r[end], ""), []) for end in ("source", "target")
            ]
            allowed += any(
                (a, b) in pairs[r["rel_type"]] for a in ends[0] for b in ends[1]
            )
        for x in [*out["entities"], *out["relations"]]:
            quotes += 1
            exact += x["quote"].strip() in prompt
    same, mentions = (
        sum(max(v.values()) for v in types.values()),
        sum(sum(v.values()) for v in types.values()),
    )
    count = lambda q: driver.execute(q, {}).rows[0][0]  # noqa: E731
    print(
        f"run {run + 1} | things {len(types)} of 10, same type {same}/{mentions} | relation names {len(names)} | relations {total}, allowed {allowed} | exact quotes {exact}/{quotes} | "
        f"in the graph {count('MATCH (e:Entity) RETURN count(e)')} things, {count('MATCH (:Entity)-[r]->(:Entity) RETURN count(r)')} relations | gaps {rag.find_gaps()} | "
        f"left out {dict(Counter(x.reason for x in report.left_out))}"
    )


if __name__ == "__main__":
    start = time.time()
    for run in range(RUNS):
        one(run)
    print(f"{time.time() - start:.0f} s, model: {llm.SPENT}")
