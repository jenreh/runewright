"""Do the statements in section 11 of the concept work? Embedded FalkorDB, invented data, no model calls.

prototype/.venv/bin/python probes/runic_changes.py"""

import re
import tempfile

from redislite import FalkorDB
from runic.ogm.driver.falkordb import FalkorDBDriver
from runic.rag.config import RagSettings
from runic.rag.models import Chunk
from runic.rag.store import GraphStore

db = FalkorDB(protocol=2)
driver = FalkorDBDriver(db.select_graph("changes"), db=db)
store = GraphStore(
    driver,
    RagSettings(
        embedding_dim=4,
        falkordb_graph="changes",
        openai_api_key="not-used",
        cache_dir=tempfile.mkdtemp(),
    ),
)
store.bootstrap_schema()


def run(cypher: str, **params: object) -> list:
    return driver.execute(cypher, params).rows


def check(name: str, got: object, want: object) -> None:
    print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}")


# R4 and R16: labels, attributes, aliases, and the place of a passage
ENTITY = """MERGE (e:Entity {canonical_key: $key})
SET e:Equipment, e.name = $name, e.type = $type, e += $attributes,
    e.aliases = $aliases, e.alias_text = $alias_text"""
for key, name, attributes, aliases in [
    ("equipment:p-101", "P-101", {"nominal_pressure": 16.0}, ["Speisepumpe"]),
    ("equipment:p-102", "P-102", {"nominal_pressure": 10.0}, []),
    ("place:hall 3", "Hall 3", {}, []),
]:
    run(
        ENTITY,
        key=key,
        name=name,
        type="Equipment" if key[0] == "e" else "Place",
        attributes=attributes,
        aliases=aliases,
        alias_text=" ".join(aliases),
    )
with store.writer() as w:
    for i, (doc, text) in enumerate(
        [
            ("a.pdf", "P-101 stands in hall 3."),
            ("b.pdf", "Hall 3 holds P-101 and P-102."),
            ("b.pdf", "The UE410-SD has IP 65/67."),
        ]
    ):
        w.add_chunk(Chunk(id=f"c{i}", text=text, source=doc, seq=i))
run(
    "MATCH (c:Chunk {id: 'c0'}) SET c.document = 'Manual A', c.section = '2 Setup', c.page = 7, c.kind = 'text'"
)
for c, e in [
    ("c0", "equipment:p-101"),
    ("c0", "place:hall 3"),
    ("c1", "equipment:p-101"),
    ("c1", "equipment:p-102"),
    ("c1", "place:hall 3"),
]:
    run(
        "MATCH (c:Chunk {id: $c}), (e:Entity {canonical_key: $e}) MERGE (c)-[:MENTIONS]->(e)",
        c=c,
        e=e,
    )
check(
    "R4 label and attribute",
    run("MATCH (e:Equipment) WHERE e.nominal_pressure > 10 RETURN e.name"),
    [["P-101"]],
)

# R5 and R7: one edge type per relation, and every source is kept
RELATE = """MATCH (s:Entity {canonical_key: $src}), (d:Entity {canonical_key: $dst})
MERGE (s)-[r:LOCATED_IN]->(d)
SET r.sources = CASE WHEN $chunk IN coalesce(r.sources, []) THEN r.sources
                     ELSE coalesce(r.sources, []) + $chunk END"""
for src, chunk in [
    ("equipment:p-101", "c0"),
    ("equipment:p-101", "c1"),
    ("equipment:p-101", "c1"),
    ("equipment:p-102", "c1"),
]:
    run(RELATE, src=src, dst="place:hall 3", chunk=chunk)
check(
    "R7 two sources, no double entry",
    run("MATCH (:Entity {name: 'P-101'})-[r:LOCATED_IN]->() RETURN r.sources"),
    [[["c0", "c1"]]],
)
EXPAND = """MATCH (s:Entity)-[r:LOCATED_IN|PART_OF]-(t:Entity)
WHERE s.canonical_key IN $keys
WITH s, r, t ORDER BY size(r.sources) DESC
WITH s, collect({name: t.name, relation: type(r), sources: r.sources})[..$most] AS facts
UNWIND facts AS f RETURN f.name, f.relation, f.sources"""
check(
    "R5 from the hall to its machines",
    run(EXPAND, keys=["place:hall 3"], most=50),
    [["P-101", "LOCATED_IN", ["c0", "c1"]], ["P-102", "LOCATED_IN", ["c1"]]],
)
check("R5 limit per thing", len(run(EXPAND, keys=["place:hall 3"], most=1)), 1)

# R13: every thing of a type, with an exact value and the documents that mention it
LIST = """MATCH (e:Entity) WHERE e.type IN $types
OPTIONAL MATCH (c:Chunk)-[:MENTIONS]->(e)
WITH e, collect(DISTINCT c.source) AS documents
WHERE size([d IN documents WHERE d IN $documents]) > 0
RETURN e.name, documents ORDER BY e.name"""
check(
    "R13 list",
    [
        [n, sorted(d)]
        for n, d in run(LIST, types=["Equipment"], documents=["a.pdf", "b.pdf"])
    ],
    [["P-101", ["a.pdf", "b.pdf"]], ["P-102", ["b.pdf"]]],
)


# R14: any word may match, no signs, sorted by score
def words(question: str) -> str:
    return "|".join(dict.fromkeys(re.findall(r"\w+", question.lower())))


SEARCH = "CALL db.idx.fulltext.queryNodes('Chunk', $q) YIELD node, score RETURN node.id, score ORDER BY score DESC LIMIT 200"
for q in ("UE410-SD: IP 65/67?", "Where is P-101?"):
    check(f"R14 {q}", bool(run(SEARCH, q=words(q))), True)

# R16: a document is replaced. Its passages go, and facts that no other passage supports go with them.
old = [r[0] for r in run("MATCH (c:Chunk {source: $s}) RETURN c.id", s="b.pdf")]
run(
    "MATCH (:Entity)-[r]->(:Entity) WHERE any(x IN r.sources WHERE x IN $old) SET r.sources = [x IN r.sources WHERE NOT x IN $old]",
    old=old,
)
run("MATCH (:Entity)-[r]->(:Entity) WHERE size(r.sources) = 0 DELETE r")
run("MATCH (c:Chunk) WHERE c.id IN $old DETACH DELETE c", old=old)
run("MATCH (e:Entity) WHERE NOT (e)<-[:MENTIONS]-(:Chunk) DETACH DELETE e")
check(
    "R16 what is left",
    [
        sorted(r[0] for r in run("MATCH (e:Entity) RETURN e.name")),
        run("MATCH ()-[r:LOCATED_IN]->() RETURN r.sources"),
    ],
    [["Hall 3", "P-101"], [[["c0"]]]],
)
