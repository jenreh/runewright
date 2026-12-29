"""What does runic 0.8.0 do with a designed ontology? Embedded FalkorDB, fake extractor, no model calls.

RUNIC=../../runic uv run --with "$RUNIC[graphrag,falkordb]" --with falkordblite==0.13.0 python runic_today.py
"""

import os
import sys
import tempfile
import warnings
from collections.abc import Callable
from typing import Any

warnings.filterwarnings("ignore")
sys.path.insert(0, os.environ["RUNIC"])  # for the fakes in runic's own tests
from redislite import FalkorDB  # noqa: E402
from runic.ogm import Repository, Session  # noqa: E402
from runic.ogm.driver.falkordb import FalkorDBDriver  # noqa: E402
from runic.rag.adapters import ParagraphChunker, TwoStageResolver  # noqa: E402
from runic.rag.config import RagSettings  # noqa: E402
from runic.rag.domain import Chunk, Extraction  # noqa: E402
from runic.rag.domain import ExtractedEntity as E  # noqa: E402
from runic.rag.domain import ExtractedRelation as R  # noqa: E402
from runic.rag.models import Entity  # noqa: E402
from runic.rag.ontology import Ontology  # noqa: E402
from runic.rag.services.ingestion import IngestionService  # noqa: E402
from runic.rag.store import GraphStore  # noqa: E402
from tests.runic.rag.fakes import FakeEmbedder  # noqa: E402

DIM = 16


def _with_settings(cls: type) -> Callable[[RagSettings], Any]:
    takes = "settings" in cls.__init__.__code__.co_varnames
    return lambda s: cls(s) if takes else cls()


CHUNKER, RESOLVER = _with_settings(ParagraphChunker), _with_settings(TwoStageResolver)
db = FalkorDB(protocol=2)


class Pump(Entity, labels=["Entity", "Pump"], primary_label="Entity"):
    """A machine that moves liquid."""

    rated_pressure_bar: float | None = None


class Counting:
    def __init__(self, fn: Callable[[Chunk], Extraction]) -> None:
        self.fn, self.calls, self.kwargs = fn, 0, []

    def extract(self, chunk: Chunk, *, entity_types: object) -> Extraction:
        self.calls += 1
        self.kwargs.append(entity_types)
        return self.fn(chunk)


def service(
    graph: str,
    fn: Callable[[Chunk], Extraction],
    onto: Ontology,
    cache: str | None = None,
) -> tuple:
    drv = FalkorDBDriver(db.select_graph(graph), db=db)
    s = RagSettings(
        embedding_dim=DIM,
        backend="falkordb",
        falkordb_graph=graph,
        openai_api_key="sk-test",
        cache_dir=cache or tempfile.mkdtemp(),
    )
    store = GraphStore(drv, s, schema_models=onto.schema_models())
    store.bootstrap_schema()
    ex = Counting(fn)
    svc = IngestionService(
        store, CHUNKER(s), ex, FakeEmbedder(DIM), RESOLVER(s), settings=s, ontology=onto
    )
    return drv, store, svc, ex


# P1 same thing typed two ways, in two documents
def p1(chunk: Chunk) -> Extraction:
    t = "Pump" if "doc A" in chunk.text else "Equipment"
    return Extraction(entities=[E(name="P-101", type=t, description="Feed pump")])


drv, _, svc, _ = service("p1", p1, Ontology.from_types(["Pump", "Equipment"]))
svc.ingest("doc A: P-101 runs.", source="a")
svc.ingest("doc B: P-101 stands.", source="b")
print(
    "P1 nodes for one real thing:",
    drv.execute("MATCH (e:Entity) RETURN e.canonical_key", {}).rows,
)


# P2 same type names, changed meaning, warm cache
def p2(_: Chunk) -> Extraction:
    return Extraction(entities=[E(name="P-101", type="Pump", description="x")])


with tempfile.TemporaryDirectory() as c:
    *_, s1, e1 = service("p2a", p2, Ontology.from_types(["Pump"]), c)
    s1.ingest("P-101 runs.", source="a")
    *_, s2, e2 = service("p2b", p2, Ontology(entity_models=[Pump]), c)
    s2.ingest("P-101 runs.", source="a")
    print(
        "P2 extractor calls first run / after ontology change:",
        e1.calls,
        "/",
        e2.calls,
        "| kwargs the extractor gets:",
        e1.kwargs,
    )

# P3 generated class: labels and typed fields after ingestion
drv, store, svc, ex = service(
    "p3",
    lambda _: Extraction(
        entities=[
            E(name="P-101", type="Pump", description="Feed pump, 16 bar"),
            E(name="Line 4", type="Pump", description="line"),
            E(name="Hall 2", type="Pump", description="hall"),
        ],
        relations=[
            R(source="P-101", target="Line 4", rel_type="PART_OF"),
            R(source="Line 4", target="Hall 2", rel_type="LOCATED_IN"),
        ],
    ),
    Ontology(entity_models=[Pump]),
)
svc.ingest("P-101 runs at 16 bar.", source="a")
print(
    "P3 labels, field:",
    drv.execute(
        "MATCH (e:Entity {name:'P-101'}) RETURN labels(e), e.rated_pressure_bar", {}
    ).rows,
)
with Session(drv) as s:
    try:
        print(
            "P3 Repository(Pump).find_all():",
            len(Repository(s, Pump).find_all()),
            "| Repository(Entity):",
            len(Repository(s, Entity).find_all()),
        )
    except Exception as x:
        print("P3 repo error", type(x).__name__, x)
# P4 expansion direction
for seed in ("pump:p-101", "pump:hall 2"):
    ents, rels = store.expand([seed], max_hops=2)
    print("P4 expand", seed, "->", len(ents), "entities,", len(rels), "relations")
# P5 relation signature is not checked, provenance overwritten
svc2 = service(
    "p3",
    lambda _: Extraction(
        entities=[
            E(name="P-101", type="Pump", description=""),
            E(name="Line 4", type="Pump", description=""),
        ],
        relations=[
            R(source="P-101", target="Line 4", rel_type="PART_OF", description="second")
        ],
    ),
    Ontology(entity_models=[Pump]),
)[2]
svc2.ingest("Second mention of P-101 and Line 4.", source="b")
print(
    "P5 PART_OF edges and evidence kept:",
    drv.execute(
        "MATCH ()-[r:RELATES_TO {rel_type:'PART_OF'}]->() RETURN count(r), collect(r.source_chunk)",
        {},
    ).rows,
)
# P6 real edge types with alternation, both directions
g = FalkorDBDriver(db.select_graph("p6"))
g.execute(
    "CREATE (:Entity:Pump {k:'p'})-[:PART_OF {source_chunk:'c1'}]->(:Entity:Line {k:'l'})-[:LOCATED_IN]->(:Entity:Room {k:'r'})",
    {},
)
print(
    "P6 typed edges from room, undirected:",
    g.execute(
        "MATCH (s:Entity {k:'r'}) MATCH p=(s)-[:PART_OF|LOCATED_IN*1..2]-(t:Entity) RETURN collect(DISTINCT t.k)",
        {},
    ).rows,
)
