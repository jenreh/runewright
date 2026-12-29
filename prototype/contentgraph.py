"""The part of a graph that is the same for every ontology: content nodes, metadata, ingestion and hybrid search.

This was the draft for runic. The changes R14 to R23 of the concept now do this inside runic, so do not build on this file.
It stays because `measure_context.py` and `measure_answers.py` produced the numbers of section 3 with it."""

from __future__ import annotations

import hashlib
import logging
import math
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Protocol

from pydantic import BaseModel
from runic.migrate.adapters.falkordb import FalkorDBAdapter
from runic.ogm import Edge, Field, Node, Relation
from runic.ogm.core.metadata import metadata as registry
from runic.rag.models import Chunk as RunicChunk
from runic.rag.models import Entity as RunicEntity

log = logging.getLogger(__name__)
NOW = lambda: datetime.now(UTC).isoformat(timespec="seconds")  # noqa: E731


# ── Classes ───────────────────────────────────────────────────────────────────


class ContentDocument(
    Node, labels=["ContentDocument"], primary_label="ContentDocument"
):
    """One file. Its fields of the project, e.g. a customer, are added by the generated package."""

    id: str = Field(primary_key=True)
    title: str
    source: str = Field(index=True)
    language: str | None = None
    media_type: str | None = None
    text_hash: str
    ontology_version: str
    created_at: str
    sections: list[ContentSection] = Relation(
        relationship="HAS_SECTION", direction="OUTGOING", target="ContentSection"
    )
    pages: list[ContentPage] = Relation(
        relationship="HAS_PAGE", direction="OUTGOING", target="ContentPage"
    )


class ContentSection(Node, labels=["ContentSection"], primary_label="ContentSection"):
    """A chapter or a part of a chapter."""

    id: str = Field(primary_key=True)
    title: str
    path: str  # all headings from the chapter to this section
    level: int
    seq: int
    source: str = Field(index=True)
    sections: list[ContentSection] = Relation(
        relationship="HAS_SECTION", direction="OUTGOING", target="ContentSection"
    )
    passages: list[Chunk] = Relation(
        relationship="HAS_CHUNK", direction="OUTGOING", target="Chunk"
    )


class ContentPage(Node, labels=["ContentPage"], primary_label="ContentPage"):
    """A page. Documents without pages have none of these."""

    id: str = Field(primary_key=True)
    number: int
    source: str = Field(index=True)
    passages: list[Chunk] = Relation(
        relationship="HAS_CHUNK", direction="OUTGOING", target="Chunk"
    )


class Chunk(RunicChunk, labels=["Chunk"], primary_label="Chunk"):
    """A passage with its embedding. In runic, these fields move into the class Chunk itself."""

    title: str = ""  # what the document is about, because a passage alone often says only "the device"
    kind: str = Field(default="text", index=True)
    section_path: str = ""
    page: int | None = Field(default=None, index=True)
    language: str | None = None
    embedding_model: str = ""  # ty: ignore[incompatible-mutable-override]
    text_hash: str = ""
    following: Chunk | None = Relation(  # ty: ignore[incompatible-mutable-override]
        relationship="NEXT_CHUNK", direction="OUTGOING", target="Chunk"
    )
    previous: Chunk | None = Relation(  # ty: ignore[incompatible-mutable-override]
        relationship="NEXT_CHUNK", direction="INCOMING", target="Chunk"
    )


class Thing(RunicEntity, labels=["Entity"], primary_label="Entity"):
    """Metadata of every thing. In runic, these fields move into the class Entity itself.

    Some narrow the type of the field in runic on purpose, which ty would refuse.
    """

    aliases: list[str] | None = None
    alias_text: str | None = Field(default=None, index_type="FULLTEXT")
    method: str | None = Field(
        default=None, index=True
    )  # model, table, pattern or person
    model: str | None = None
    confidence: float | None = None
    review: str = Field(default="open", index=True)  # ty: ignore[incompatible-mutable-override]  # open, confirmed or rejected
    ontology_version: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    passages: list[Chunk] = Relation(  # ty: ignore[incompatible-attribute-override]
        relationship="MENTIONS",
        direction="INCOMING",
        target="Chunk",
        edge_model="Mention",
    )


class Mention(Edge, type="MENTIONS"):
    """Leads from a passage to a thing, and back from the thing to its content."""

    quote: str | None = None
    method: str | None = None


class Fact(Edge, type="FACT"):
    """Metadata of every relation. `sources` holds the ids of the passages, so a relation also leads to its content."""

    sources: list[str] | None = None
    quotes: list[str] | None = None
    documents: list[str] | None = None
    method: str | None = None
    model: str | None = None
    confidence: float | None = None
    review: str | None = None
    ontology_version: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


def use(cls: type) -> type:
    """A class of the project takes the place of the class with the same labels, e.g. a document with the field `customer`."""
    for old in [
        c
        for c, meta in registry._nodes.items()  # noqa: SLF001
        if c is not cls and set(meta.labels) == set(registry._nodes[cls].labels)  # noqa: SLF001
    ]:
        registry._nodes.pop(old)  # noqa: SLF001
    return cls


for old in (
    RunicChunk,
    RunicEntity,
):  # runic takes the first class with the same labels, so the old ones must go while the fields are not in runic
    registry._nodes.pop(old, None)  # noqa: SLF001
CONTENT = [ContentDocument, ContentSection, ContentPage, Chunk, Thing, Mention]


# ── Input ─────────────────────────────────────────────────────────────────────


class Block(BaseModel):
    """A paragraph, a table or a caption, as the reader found it."""

    text: str
    headings: list[str] = []
    page: int | None = None
    kind: str = "text"
    key: str = ""


class ParsedDocument(BaseModel):
    source: str
    title: str
    blocks: list[Block]
    language: str | None = None
    media_type: str | None = None
    metadata: dict[str, Any] = {}


class Extractor(Protocol):
    def __call__(self, block: Block, document: ParsedDocument) -> Any: ...


class Embedder(Protocol):
    size: int
    mode: str

    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...  # passages

    def embed(self, text: str) -> list[float]: ...  # a question


@dataclass(frozen=True)
class Spec:
    """What the pipeline needs to know about an ontology. Written by the generator."""

    name: str
    version: str
    hash: str
    main: str
    types: dict[str, dict]  # name -> parent, key, within, attributes {name: type}
    relations: dict[str, dict]  # name -> pairs, attributes
    metadata: list[dict] = field(default_factory=list)
    content: dict = field(default_factory=dict)


# ── From a document to content nodes ──────────────────────────────────────────


def norm(text: str) -> str:
    """A name without case and signs, so that different spellings of a name get the same key."""
    return " ".join(
        re.sub(r"[\W_]+", " ", unicodedata.normalize("NFC", text).lower()).split()
    )


def chapters(headings: list[str], seen: dict[str, list[str]]) -> list[str]:
    """Many PDF files only give the last heading. Its number shows the chapter above it, e.g. 2.3.1 belongs to 2.3 and 2."""
    if len(headings) == 1 and (m := re.match(r"(\d+(?:\.\d+)*)\.?\s+\S", headings[0])):
        number = m[1].split(".")
        above = next(
            (
                seen[".".join(number[:n])]
                for n in range(len(number) - 1, 0, -1)
                if ".".join(number[:n]) in seen
            ),
            [],
        )
        seen[m[1]] = [*above, headings[0]]
        return seen[m[1]]
    return headings


def cut(text: str, size: int, kind: str) -> list[str]:
    """Cut at line ends. Every part of a table begins with the header of the table."""
    if len(text) <= size * 1.5:
        return [text]
    lines = [
        part
        for line in text.split("\n")
        for part in (
            [line]
            if len(line) <= size
            else re.findall(rf".{{1,{size}}}(?:\s|$)|\S+", line)
        )
    ]
    head = lines[0] if kind == "table" and len(lines[0]) < size / 2 else ""
    parts = [""]
    for line in lines:
        if parts[-1] and len(parts[-1]) + len(line) > size:
            parts.append(f"{head}\n" if head else "")
        parts[-1] += line + "\n"
    return [p.strip() for p in parts if p.strip()]


def content(doc: ParsedDocument, size: int, title: str = "") -> dict[str, list[dict]]:
    """All content nodes and the edges between them. This step needs neither the ontology nor a model."""
    d = "d" + hashlib.sha256(doc.source.encode()).hexdigest()[:12]
    out: dict[str, list[dict]] = {
        "sections": [],
        "pages": [],
        "chunks": [],
        "edges": [],
    }
    sections: dict[tuple, str] = {}
    pages: dict[int, str] = {}
    seen: dict[str, list[str]] = {}
    last = None
    link = lambda kind, a, b: out["edges"].append({"kind": kind, "a": a, "b": b})  # noqa: E731
    for i, block in enumerate(doc.blocks):
        path = tuple(chapters([h for h in block.headings if h], seen))
        above = d
        for n in range(1, len(path) + 1):
            if path[:n] not in sections:
                sections[path[:n]] = f"{d}-s{len(sections)}"
                out["sections"].append(
                    {
                        "id": sections[path[:n]],
                        "title": path[n - 1],
                        "path": " > ".join(path[:n]),
                        "level": n,
                        "seq": len(sections) - 1,
                        "source": doc.source,
                    }
                )
                link("HAS_SECTION", above, sections[path[:n]])
            above = sections[path[:n]]
        if block.page is not None and block.page not in pages:
            pages[block.page] = f"{d}-p{block.page}"
            out["pages"].append(
                {"id": pages[block.page], "number": block.page, "source": doc.source}
            )
            link("HAS_PAGE", d, pages[block.page])
        for part in cut(block.text, size, block.kind):
            c = {
                "id": f"{d}-c{len(out['chunks'])}",
                "text": part,
                "source": doc.source,
                "title": title or doc.title,
                "seq": len(out["chunks"]),
                "kind": block.kind,
                "section_path": " > ".join(path),
                "page": block.page,
                "language": doc.language,
                "text_hash": hashlib.sha256(part.encode()).hexdigest()[:16],
                "block": i,
            }
            out["chunks"].append(c)
            link("HAS_CHUNK", above, c["id"])
            if block.page is not None:
                link("HAS_CHUNK", pages[block.page], c["id"])
            if last:
                link("NEXT_CHUNK", last, c["id"])
            last = c["id"]
    return out


# ── Ingestion ─────────────────────────────────────────────────────────────────


@dataclass
class Report:
    written: Counter = field(default_factory=Counter)
    left_out: list[tuple[str, str]] = field(default_factory=list)  # reason, what


def convert(value: str, kind: str) -> Any:
    """The type of the attribute decides. A value that does not fit gives None and is reported."""
    if kind == "number":
        m = re.search(r"-?\d+(?:[.,]\d+)?", value)
        return float(m[0].replace(",", ".")) if m else None
    if kind == "date":
        try:
            return date.fromisoformat(value.strip()).isoformat()
        except ValueError:
            return None
    if kind == "yes_no":
        return {
            "yes": True,
            "ja": True,
            "true": True,
            "no": False,
            "nein": False,
            "false": False,
        }.get(value.strip().lower())
    return value


class GraphPipeline:
    def __init__(
        self,
        driver: Any,
        spec: Spec,
        models: list[type],
        *,
        embedder: Embedder,
        extractor: Extractor,
        subject: Callable[[ParsedDocument], dict] | None = None,
        model: str = "",
    ):
        (
            self.driver,
            self.spec,
            self.models,
            self.embedder,
            self.extractor,
            self.subject,
            self.model,
        ) = driver, spec, models, embedder, extractor, subject, model

    def run(self, cypher: str, **params: Any) -> list[list]:
        return self.driver.execute(cypher, params).rows

    def many(self, cypher: str, rows: Iterable[dict], **params: Any) -> int:
        rows = list(rows)
        for i in range(0, len(rows), 500):
            self.run("UNWIND $rows AS x " + cypher, rows=rows[i : i + 500], **params)
        return len(rows)

    def bootstrap(self) -> None:
        """Indexes that need the size of the embedding. The other indexes are in the generated migration."""
        db, graph = self.driver.falkordb_connection()
        try:
            FalkorDBAdapter(db, graph).create_vector_index(
                "Chunk", "embedding", self.embedder.size, "cosine"
            )
        except Exception as exc:  # noqa: BLE001
            if "already" not in str(exc).lower():
                raise

    def ingest(self, doc: ParsedDocument) -> Report:
        report, new = (
            Report(),
            hashlib.sha256(
                (self.spec.hash + doc.model_dump_json()).encode()
            ).hexdigest()[:16],
        )
        if self.run(
            "MATCH (d:ContentDocument {source: $s, text_hash: $h}) RETURN d.id",
            s=doc.source,
            h=new,
        ):
            report.written["unchanged"] += 1
            return report
        self.remove(doc.source)
        about = (
            self.subject(doc) if self.subject else {"name": doc.title, "aliases": []}
        )
        parts = content(doc, self.spec.content.get("chunk_size", 1200), about["name"])
        self._write_content(doc, parts, new, report)
        self._write_facts(doc, parts, about, report)
        return report

    def remove(self, source: str) -> None:
        """Remove a document, and every fact that no other document supports."""
        old = [
            r[0] for r in self.run("MATCH (c:Chunk {source: $s}) RETURN c.id", s=source)
        ]
        if not old:
            return
        self.run(
            "MATCH (c:Chunk {source: $s})-[:MENTIONS]->(:Entity)-[r]->(:Entity) WHERE any(x IN r.sources WHERE x IN $old) SET r.quotes = [i IN range(0, size(r.sources) - 1) WHERE NOT r.sources[i] IN $old | r.quotes[i]], r.sources = [x IN r.sources WHERE NOT x IN $old], r.documents = [x IN r.documents WHERE x <> $s]",
            s=source,
            old=old,
        )
        self.run("MATCH (:Entity)-[r]->(:Entity) WHERE size(r.sources) = 0 DELETE r")
        for label in ("Chunk", "ContentSection", "ContentPage", "ContentDocument"):
            self.run(f"MATCH (n:{label} {{source: $s}}) DETACH DELETE n", s=source)
        self.run("MATCH (e:Entity) WHERE NOT (e)<-[:MENTIONS]-(:Chunk) DETACH DELETE e")

    def _write_content(
        self, doc: ParsedDocument, parts: dict, text_hash: str, report: Report
    ) -> None:
        d = "d" + hashlib.sha256(doc.source.encode()).hexdigest()[:12]
        known = {m["name"]: m for m in self.spec.metadata}
        mine = {}
        for k, v in doc.metadata.items():
            value = (
                convert(str(v), known[k]["type"])
                if k in known and "document" in known[k]["applies_to"]
                else None
            )
            mine[k] = value
            if value is None:
                report.left_out.append(
                    (
                        "metadata that the ontology does not name, or with a wrong type",
                        f"{k} = {v}",
                    )
                )
        mine = {k: v for k, v in mine.items() if v is not None}
        copied = {k: v for k, v in mine.items() if "passage" in known[k]["applies_to"]}
        self.run(
            "CREATE (n:ContentDocument {id: $id}) SET n += $p",
            id=d,
            p={
                "title": doc.title,
                "source": doc.source,
                "language": doc.language,
                "media_type": doc.media_type,
                "text_hash": text_hash,
                "ontology_version": self.spec.version,
                "created_at": NOW(),
                **mine,
            },
        )
        vectors = self.embedder.embed_batch(
            [self.embedded_text(c) for c in parts["chunks"]]
        )
        for label, rows in (
            ("ContentSection", parts["sections"]),
            ("ContentPage", parts["pages"]),
        ):
            report.written[label] += self.many(
                f"CREATE (n:{label} {{id: x.id}}) SET n += x", rows
            )
        report.written["Chunk"] += self.many(
            "CREATE (n:Chunk {id: x.id}) SET n += x.p, n.embedding = vecf32(x.v)",
            (
                {
                    "id": c["id"],
                    "p": {
                        **{
                            k: v for k, v in c.items() if k != "block" and v is not None
                        },
                        "embedding_model": self.embedder.mode,
                        **copied,
                    },
                    "v": v,
                }
                for c, v in zip(parts["chunks"], vectors, strict=False)
            ),
        )
        groups = defaultdict(list)
        for e in parts["edges"]:
            a = (
                "ContentDocument"
                if e["a"] == d
                else {"s": "ContentSection", "p": "ContentPage", "c": "Chunk"}[
                    e["a"].split("-")[1][0]
                ]
            )
            b = {"s": "ContentSection", "p": "ContentPage", "c": "Chunk"}[
                e["b"].split("-")[1][0]
            ]
            groups[a, e["kind"], b].append(e)
        for (a, kind, b), rows in groups.items():
            report.written[kind] += self.many(
                f"MATCH (a:{a} {{id: x.a}}), (b:{b} {{id: x.b}}) CREATE (a)-[:{kind}]->(b)",
                rows,
            )

    @staticmethod
    def embedded_text(chunk: dict) -> str:
        """The headings are part of the embedded text. The title is not, because it is the same for all passages of a document and makes them alike."""
        return "\n".join(filter(None, [chunk["section_path"], chunk["text"]]))

    @staticmethod
    def place(here: list[dict], quote: str, name: str) -> dict:
        """The passage that holds the quote. A long block has several passages."""
        return next(
            (
                c
                for text in (quote[:80], name)
                if text
                for c in here
                if text in c["text"]
            ),
            here[0],
        )

    def _write_facts(
        self, doc: ParsedDocument, parts: dict, about: dict, report: Report
    ) -> None:
        spec = self.spec
        within = {n for n, t in spec.types.items() if t["within"]}
        measured = {n for n, t in spec.types.items() if "value" in t["attributes"]}
        same = {
            norm(a): about["name"]
            for a in [*about["aliases"], *about.get("titles", []), about["name"]]
        }
        chunks = defaultdict(list)
        for c in parts["chunks"]:
            chunks[c["block"]].append(c)
        things, facts, mentions = {}, {}, {}

        def full(name: str, typ: str) -> str:
            return same.get(norm(name), name) if typ == spec.main else name

        for i, block in enumerate(doc.blocks):
            found = self.extractor(block, doc)
            if not found:
                continue
            owner: dict[tuple, str] = {}
            for r in found["relations"]:
                if r["target_type"] in measured or r["source_type"] in within | {
                    spec.main
                }:
                    owner.setdefault(
                        (norm(r["target"]), r["target_type"]),
                        full(r["source"], r["source_type"]),
                    )

            def key(name: str, typ: str) -> str:
                name = full(name, typ)
                scope = (
                    f"{norm(owner.get((norm(name), typ), about['name']))}/"  # noqa: B023
                    if typ in within
                    else ""
                )
                return f"{typ}:{scope}{norm(name)}"

            def thing(name: str, typ: str, quote: str, extra: dict, method: str) -> str:
                k = key(name, typ)
                t = things.setdefault(
                    k,
                    {
                        "k": k,
                        "type": typ,
                        "p": {
                            "name": full(name, typ),
                            "type": typ,
                            "description": quote[:300],
                        },
                        "method": method,
                    },
                )
                for a, v in extra.items():
                    if a not in spec.types[typ]["attributes"]:
                        if v:
                            report.left_out.append(
                                (
                                    f"value without an attribute in {typ}",
                                    f"{name}: {a} = {v}"[:120],
                                )
                            )
                    elif (
                        v
                        and (value := convert(str(v), spec.types[typ]["attributes"][a]))
                        is None
                    ):
                        report.left_out.append(
                            (f"value that does not fit {typ}.{a}", f"{name}: {v}"[:120])
                        )
                    elif v and str(value) not in str(t["p"].get(a, "")):
                        t["p"][a] = (
                            "; ".join(filter(None, [t["p"].get(a), value]))[:600]
                            if isinstance(value, str)
                            else value
                        )
                mentions.setdefault(
                    (self.place(chunks[i], quote, name)["id"], k),  # noqa: B023
                    {"quote": quote[:300], "method": method},
                )
                return k

            method = "table" if block.kind == "table" and found.get("map") else "model"
            for e in found["entities"]:
                if e["type"] not in spec.types or not norm(e["name"]):
                    report.left_out.append(
                        (
                            "type Other"
                            if e["type"] == "Other"
                            else "unknown type or empty name",
                            e["name"][:120],
                        )
                    )
                    continue
                extra = {"value": e.get("value"), **(e.get("attributes") or {})}
                if e.get("key") and spec.types[e["type"]]["key"]:
                    extra[spec.types[e["type"]]["key"]] = e["key"]
                thing(e["name"], e["type"], e["quote"], extra, method)
            for r in found["relations"]:
                if [r["source_type"], r["target_type"]] not in spec.relations.get(
                    r["rel_type"], {}
                ).get("pairs", []):
                    report.left_out.append(
                        (
                            "relation that the ontology does not allow",
                            f"{r['source_type']} {r['rel_type']} {r['target_type']}",
                        )
                    )
                    continue
                a, b = (
                    thing(r["source"], r["source_type"], r["quote"], {}, method),
                    thing(r["target"], r["target_type"], r["quote"], {}, method),
                )
                if a == b:
                    report.left_out.append(
                        (
                            "relation of a thing with itself",
                            f"{r['source']} {r['rel_type']}"[:120],
                        )
                    )
                    continue
                f = facts.setdefault(
                    (a, r["rel_type"], b),
                    {"sources": [], "quotes": [], "method": method},
                )
                if (c := self.place(chunks[i], r["quote"], r["target"])["id"]) not in f[
                    "sources"
                ]:
                    f["sources"].append(c)
                    f["quotes"].append(r["quote"][:300])
        self._save(doc, things, facts, mentions, report)

    def _save(
        self,
        doc: ParsedDocument,
        things: dict,
        facts: dict,
        mentions: dict,
        report: Report,
    ) -> None:
        now = NOW()
        stamp = {
            "model": self.model,
            "version": self.spec.version,
            "now": now,
            "doc": doc.source,
        }
        by_type = defaultdict(list)
        for t in things.values():
            by_type[t["type"]].append(t)
        for (
            typ,
            rows,
        ) in by_type.items():  # the labels come from the spec, never from the model
            report.written["things"] += self.many(
                f"MERGE (e:Entity {{canonical_key: x.k}}) ON CREATE SET e.created_at = $now, e.review = 'open' SET e:{':'.join(filter(None, [self.spec.types[typ]['parent'], typ]))}, e += x.p, e.method = x.method, e.model = $model, e.ontology_version = $version, e.updated_at = $now",
                rows,
                **stamp,
            )
        report.written["MENTIONS"] += self.many(
            "MATCH (c:Chunk {id: x.c}), (e:Entity {canonical_key: x.k}) MERGE (c)-[m:MENTIONS]->(e) SET m.quote = x.quote, m.method = x.method",
            ({"c": c, "k": k, **m} for (c, k), m in mentions.items()),
        )
        by_rel = defaultdict(list)
        for (a, rel, b), f in facts.items():
            by_rel[rel].append({"a": a, "b": b, **f})
        for rel, rows in by_rel.items():
            report.written["relations"] += self.many(
                f"MATCH (a:Entity {{canonical_key: x.a}}), (b:Entity {{canonical_key: x.b}}) MERGE (a)-[r:{rel}]->(b) ON CREATE SET r.created_at = $now, r.review = 'open' "
                "SET r.sources = coalesce(r.sources, []) + x.sources, r.quotes = coalesce(r.quotes, []) + x.quotes, r.documents = coalesce(r.documents, []) + $doc, r.method = x.method, r.model = $model, r.ontology_version = $version, r.updated_at = $now",
                rows,
                **stamp,
            )

    def check(self) -> dict[str, int]:
        """Everything here must be 0. The content layer is not optional, so a graph with a hole in it is an error."""
        one = lambda q: self.run(q)[0][0]  # noqa: E731
        return {
            "things that lead to no passage": one(
                "MATCH (e:Entity) WHERE NOT (e)<-[:MENTIONS]-(:Chunk) RETURN count(e)"
            ),
            "relations without a source": one(
                "MATCH (:Entity)-[r]->(:Entity) WHERE r.sources IS NULL OR size(r.sources) = 0 RETURN count(r)"
            ),
            "passages without an embedding": one(
                "MATCH (c:Chunk) WHERE c.embedding IS NULL RETURN count(c)"
            ),
            "passages without a section or document": one(
                "MATCH (c:Chunk) WHERE NOT (c)<-[:HAS_CHUNK]-() RETURN count(c)"
            ),
            "breaks in the order of the passages": one(
                "MATCH (c:Chunk) WHERE c.seq > 0 AND NOT (c)<-[:NEXT_CHUNK]-(:Chunk) RETURN count(c)"
            ),
            "relations that lead to a missing passage": one(
                "MATCH (:Entity)-[r]->(:Entity) UNWIND r.sources AS s OPTIONAL MATCH (c:Chunk {id: s}) WITH s, c WHERE c IS NULL RETURN count(s)"
            ),
        }


# ── Hybrid search ─────────────────────────────────────────────────────────────

STOP = {
    "de": "aber als am an auch auf aus bei bis das dass dem den der des die durch ein eine einem einen einer eines er es für hat haben ich im in ist kann mit muss nach nicht oder sich sie sind und vom von vor was welche welchem welchen welcher welches wenn wer werden wie wird wo wofür zu zum zur",
    "en": "a an and are as at be by can do does for from how in is it of on or that the this to was what when where which who why with",
}
STOP_WORDS = {w for words in STOP.values() for w in words.split()}


def bm25(texts: dict[str, str], question: str) -> list[str]:
    """Sort the found passages again. Words are cut to seven letters."""
    words = lambda t: [w[:7] for w in re.findall(r"\w+", t.lower()) if len(w) > 2]  # noqa: E731
    bags = {k: Counter(words(t)) for k, t in texts.items()}
    often, n = Counter(w for b in bags.values() for w in b), len(bags)
    mean = sum(b.total() for b in bags.values()) / max(1, n)
    ask = sorted(
        set(words(question))
    )  # the order must be fixed, else the sum differs in the last digit
    points = {
        k: sum(
            math.log(1 + (n - often[w] + 0.5) / (often[w] + 0.5))
            * b[w]
            * 2.2
            / (b[w] + 1.2 * (0.25 + 0.75 * b.total() / mean))
            for w in ask
            if w in b
        )
        for k, b in bags.items()
    }
    return sorted((k for k in points if points[k] > 0), key=lambda k: (-points[k], k))


@dataclass
class Found:
    hits: list[str]
    passages: list[dict]  # in the order of the best hit, neighbors stand next to it
    facts: list[str]

    def text(self) -> str:
        blocks = [
            f"[{p['title']}{', S. ' + str(p['page']) if p['page'] else ''}] {p['section_path']}\n{p['text']}"
            for p in self.passages
        ]
        return "\n\n".join(
            [*blocks, *(["Fakten:\n" + "\n".join(self.facts)] if self.facts else [])]
        )


class HybridSearch:
    """Words and meaning find the passages. The graph then adds what belongs to them."""

    def __init__(self, pipeline: GraphPipeline):
        self.p, self.settings = pipeline, pipeline.spec.content

    def words(self, question: str, k: int, where: str, params: dict) -> list[str]:
        """Every word is searched alone, so no sign can change the meaning of the search. A rare word counts more than a common one.
        The score of FalkorDB is not used, because it differs between two runs with the same data."""
        ask = list(
            dict.fromkeys(
                w
                for w in re.findall(r"\w+", question.lower())
                if len(w) > 1 and w not in STOP_WORDS
            )
        )
        if not ask:
            return []
        rows = self.p.run(
            "MATCH (c:Chunk) WITH count(c) AS n UNWIND $w AS w CALL db.idx.fulltext.queryNodes('Chunk', w) YIELD node AS c WITH n, w, collect(DISTINCT c) AS found "
            "WITH found, log(1 + (n - size(found) + 0.5) / (size(found) + 0.5)) AS rare UNWIND found AS c WITH c, sum(rare) AS weight "
            f"{where} RETURN c.id, c.section_path, c.text ORDER BY weight DESC, c.id LIMIT 200",
            w=ask,
            **params,
        )
        return bm25({i: f"{s}\n{t}" for i, s, t in rows}, question)[:k]

    def meaning(self, question: str, k: int, where: str, params: dict) -> list[str]:
        wide = (
            k * 8 if where else k
        )  # the filter works after the search, so more hits are needed
        rows = self.p.run(
            f"CALL db.idx.vector.queryNodes('Chunk', 'embedding', {int(wide)}, vecf32($v)) YIELD node AS c, score {where} RETURN c.id ORDER BY score LIMIT {int(k)}",
            v=self.p.embedder.embed(question),
            **params,
        )
        return [r[0] for r in rows]

    def find(
        self,
        question: str,
        k: int = 10,
        *,
        way: str = "both",
        only: dict[str, Any] | None = None,
        each: int = 0,
    ) -> list[str]:
        allowed = {"source", "kind", "language", "page"} | {
            m["name"] for m in self.p.spec.metadata if "passage" in m["applies_to"]
        }
        if wrong := set(only or {}) - allowed:
            raise ValueError(
                f"no filter for {sorted(wrong)}, only for {sorted(allowed)}"
            )
        where = (
            "WHERE " + " AND ".join(f"c.{name} = $only_{name}" for name in only)
            if only
            else ""
        )
        params = {f"only_{name}": value for name, value in (only or {}).items()}
        lists = [
            f(question, 60, where, params)
            for name, f in (("words", self.words), ("meaning", self.meaning))
            if way in (name, "both")
        ]
        points: defaultdict[str, float] = defaultdict(float)
        for found in lists:
            for i, c in enumerate(found):
                points[c] += 1 / (61 + i)
        ranked, first, seen = (
            sorted(points, key=lambda c: (-points[c], c)),
            [],
            Counter(),
        )
        for c in (
            ranked if each and not self.named(question) else []
        ):  # every document first gets its own best hits, so that none is left out
            seen[c.rsplit("-", 1)[0]] += 1
            if seen[c.rsplit("-", 1)[0]] <= each:
                first.append(c)
        return list(dict.fromkeys([*first, *ranked]))[:k]

    def named(self, question: str) -> bool:
        """True if the question holds the title of a document. Then it does not ask about all documents."""
        ask = f" {norm(question)} "
        return any(
            f" {norm(t)} " in ask
            for (t,) in self.p.run("MATCH (c:Chunk) RETURN DISTINCT c.title")
            if norm(t)
        )

    def around(
        self,
        hits: list[str],
        *,
        before: int = 1,
        after: int = 1,
        page: bool = False,
        chapter: bool = False,
    ) -> list[str]:
        """The hits together with their neighbors, in the order of the best hit."""
        near: dict[str, list[tuple[int, str]]] = defaultdict(list)
        ask = (
            [
                f"MATCH (c:Chunk)<-[:NEXT_CHUNK*1..{before}]-(n:Chunk) WHERE c.id IN $h RETURN c.id, n.seq, n.id"
            ]
            if before
            else []
        )
        ask += (
            [
                f"MATCH (c:Chunk)-[:NEXT_CHUNK*1..{after}]->(n:Chunk) WHERE c.id IN $h RETURN c.id, n.seq, n.id"
            ]
            if after
            else []
        )
        ask += (
            [
                "MATCH (c:Chunk)<-[:HAS_CHUNK]-(:ContentPage)-[:HAS_CHUNK]->(n:Chunk) WHERE c.id IN $h RETURN c.id, n.seq, n.id"
            ]
            if page
            else []
        )
        ask += (
            [
                "MATCH (c:Chunk)<-[:HAS_CHUNK]-(:ContentSection)-[:HAS_CHUNK]->(n:Chunk) WHERE c.id IN $h RETURN c.id, n.seq, n.id"
            ]
            if chapter
            else []
        )
        for q in ask:
            for c, seq, n in self.p.run(q, h=hits):
                near[c].append((seq, n))
        out: dict[str, None] = {}
        for h in hits:
            for _, n in sorted({*near[h], (int(h.rsplit("-c", 1)[1]), h)}):
                out.setdefault(n)
        return list(out)

    def facts(self, hits: list[str], limit: int = 100) -> list[str]:
        """Relations that were read in the hits come first, then other relations of the same things."""
        rows = self.p.run(
            "MATCH (c:Chunk)-[:MENTIONS]->(a:Entity)-[r]->(b:Entity) WHERE c.id IN $h WITH DISTINCT a, r, b, any(x IN r.sources WHERE x IN $h) AS here ORDER BY here DESC, size(r.sources) DESC LIMIT $n "
            "RETURN a.type, a.name, type(r), b.type, b.name, b.value, r.documents",
            h=hits,
            n=limit,
        )
        return [
            f"{at} {a} {rel} {bt} {b}{' = ' + v if v else ''} [{', '.join(dict.fromkeys(d))}]"
            for at, a, rel, bt, b, v, d in rows
        ]

    def search(
        self,
        question: str,
        k: int = 10,
        *,
        way: str = "both",
        only: dict | None = None,
        page: bool = False,
        chapter: bool = False,
        facts: int = 0,
        around: int | None = None,
        each: int = 0,
        **steps: int,
    ) -> Found:
        """`around` is the number of the best hits that get their neighbors. The other hits stay as they are."""
        hits = self.find(question, k, way=way, only=only, each=each)
        best = hits[:around]
        wide = {
            "before": self.settings.get("before", 1),
            "after": self.settings.get("after", 1),
            **steps,
        }
        ids = list(
            dict.fromkeys(
                [*self.around(best, page=page, chapter=chapter, **wide), *hits]
            )
        )
        rows = {
            r[0]: dict(
                zip(
                    ("id", "source", "title", "page", "section_path", "text"),
                    r,
                    strict=False,
                )
            )
            for r in self.p.run(
                "MATCH (c:Chunk) WHERE c.id IN $h RETURN c.id, c.source, c.title, c.page, c.section_path, c.text",
                h=ids,
            )
        }
        return Found(
            hits, [rows[i] for i in ids], self.facts(hits, facts) if facts else []
        )
