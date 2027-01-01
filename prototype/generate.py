"""Turns an ontology file into a Python package for runic. This was the draft for the command `python -m runic.rag generate` (change R22 of the concept). Use that command. The packages in `examples/generated` come from it.

python generate.py <ontology.yaml> <target folder> [--check]

models.py, extraction.py, pipeline.py, the migration and the lock file are written again each time. custom.py is written once and then belongs to the project.
With --check nothing is written, and the exit code is 1 if a file differs from the ontology."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
from collections.abc import Collection
from pathlib import Path
from textwrap import wrap

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import STANDARD, OntologyFile, RelationType, load

GENERATOR = "0.1"
PY = {"text": "str", "number": "float", "date": "date", "yes_no": "bool"}
STANDARD_CONTENT = ["ContentDocument", "ContentSection", "ContentPage", "Chunk"]


def camel(name: str) -> str:
    return "".join(w.capitalize() for w in name.lower().split("_")) + "Edge"


def doc(text: str, indent: str = "    ") -> str:
    """Text from the ontology only gets into the code as a checked string, never as code."""
    safe = " ".join(text.split()).replace("\\", "\\\\").replace('"', '\\"')
    lines = wrap(safe, 100, break_long_words=False, break_on_hyphens=False) or [""]
    return f'{indent}"""' + f"\n{indent}".join(lines) + '"""'


def literal(value: object, indent: int = 0) -> str:
    """A readable Python literal, one entry in each line for large dictionaries."""
    if isinstance(value, dict) and value and len(repr(value)) > 110 - indent:
        pad = " " * (indent + 4)
        return (
            "{\n"
            + "".join(
                f"{pad}{k!r}: {literal(v, indent + 4)},\n" for k, v in value.items()
            )
            + " " * indent
            + "}"
        )
    if isinstance(value, list) and value and len(repr(value)) > 110 - indent:
        pad = " " * (indent + 4)
        return (
            "[\n"
            + "".join(f"{pad}{literal(v, indent + 4)},\n" for v in value)
            + " " * indent
            + "]"
        )
    return repr(value)


def fields(attributes: list, taken: Collection[str] = frozenset()) -> list[str]:
    out = []
    for a in attributes:
        note = f"  # {a.unit!r}" if a.unit else ""
        out.append(f"    {a.name}: {PY[a.type]} | None = None{note}")
    return out


def targets(o: OntologyFile, relation: RelationType, source: str) -> str:
    """One target gives a typed list. Several targets give the base class, and runic still returns the right classes."""
    ends = sorted({b for a, b in relation.pairs if a == source})
    return ends[0] if len(ends) == 1 else "Thing"


def models(o: OntologyFile, head: str) -> str:
    rels = [r for r in o.relations if r.status != "rejected"]
    names = [t.name for t in o.usable()]
    document = [m for m in o.metadata if "document" in m.applies_to]
    passage = [m for m in o.metadata if "passage" in m.applies_to]
    out = [
        head,
        '"""Classes of the graph. The ontology defines the things and relations, and the content nodes are always the same."""',
        "from __future__ import annotations",
        "",
    ]
    if any(a.type == "date" for x in [*o.types, *rels] for a in x.attributes) or any(
        m.type == "date" for m in o.metadata
    ):
        out += ["from datetime import date", ""]
    out += [
        "import contentgraph as content",
        "from runic import ogm",
        "",
        "# Content nodes. Every thing and every relation leads to these.",
        "",
    ]
    own = {
        "ContentDocument": document,
        "Chunk": passage,
        "Thing": [m for m in o.metadata if "thing" in m.applies_to],
    }
    out += [
        f"{n} = content.{n}"
        for n in [*STANDARD_CONTENT, "Thing", "Mention"]
        if not own.get(n)
    ]
    for name, extra in own.items():
        if extra:
            label = "Entity" if name == "Thing" else name
            out += [
                "",
                "",
                "@content.use",
                f"class {name}(content.{name}, labels=[{label!r}], primary_label={label!r}):",
                '    """With the metadata of the project."""',
                "",
                *fields(extra),
            ]
    out += ["", "", "# Relations"]
    shared = [m for m in o.metadata if "relation" in m.applies_to]
    for r in rels:
        out += [
            "",
            "",
            f"class {camel(r.name)}(content.Fact, type={r.name!r}):",
            doc(
                f"{r.definition} Allowed: "
                + "; ".join(f"{a} to {b}" for a, b in r.pairs)
                + "."
            ),
            *([""] if r.attributes or shared else []),
            *fields([*r.attributes, *shared]),
        ]
    out += ["", "", "# Things"]
    parents = [t.name for t in o.types if t.abstract and t.status != "rejected"]
    for t in sorted(
        (t for t in o.types if t.status != "rejected"),
        key=lambda t: t.parent is not None,
    ):
        base = t.parent or "Thing"
        labels = ["Entity", *([t.parent] if t.parent else []), t.name]
        own = {a.name for a in t.attributes} | STANDARD
        links = []
        for r in rels:
            if any(a == t.name for a, _ in r.pairs):
                attr = r.name.lower() + ("_links" if r.name.lower() in own else "")
                target = targets(o, r, t.name)
                links.append(
                    f'    {attr}: list[{target}] = ogm.Relation(relationship={r.name!r}, direction="OUTGOING", target={target!r}, edge_model={camel(r.name)!r})'
                )
        out += [
            "",
            "",
            f'class {t.name}({base}, labels={labels!r}, primary_label="Entity"):',
            doc(t.definition + (f" {t.not_}" if t.not_ else "")),
            *([""] if t.attributes or links else []),
            *fields(t.attributes),
            *links,
        ]
    out += [
        "",
        "",
        f"THINGS = [{', '.join([*parents, *names])}]",
        f"RELATIONS = [{', '.join(camel(r.name) for r in rels)}]",
        "ALL = [ContentDocument, ContentSection, ContentPage, Chunk, Thing, Mention, *THINGS, *RELATIONS]",
        "",
    ]
    return "\n".join(out)


def extraction(o: OntologyFile, head: str) -> str:
    rels = [r for r in o.relations if r.status != "rejected"]
    value = any(a.name == "value" for t in o.usable() for a in t.attributes)
    return "\n".join(
        [
            head,
            '"""What the small model reads and what it may answer."""',
            "from __future__ import annotations",
            "",
            "from typing import Literal",
            "",
            "from pydantic import BaseModel, ConfigDict",
            "",
            "ThingType = Literal[\n"
            + "".join(f"    {n!r},\n" for n in [*(t.name for t in o.usable()), "Other"])
            + "]",
            "RelationType = Literal[\n"
            + "".join(f"    {r.name!r},\n" for r in rels)
            + "]",
            "",
            "",
            "class Strict(BaseModel):",
            '    model_config = ConfigDict(extra="forbid")',
            "",
            "",
            "class FoundThing(Strict):",
            "    name: str",
            "    type: ThingType",
            *(["    value: str"] if value else []),
            "    quote: str",
            "",
            "",
            "class FoundRelation(Strict):",
            "    source: str",
            "    rel_type: RelationType",
            "    target: str",
            "    quote: str",
            "",
            "",
            "class Extraction(Strict):",
            "    entities: list[FoundThing]",
            "    relations: list[FoundRelation]",
            "",
            "",
            "ONTOLOGY = (\n"
            + "".join(f"    {line + chr(10)!r}\n" for line in o.card().split("\n"))
            + ")",
            "",
        ]
    )


def spec(o: OntologyFile, digest: str) -> dict:
    return {
        "types": {
            t.name: {
                "parent": t.parent,
                "key": t.key,
                "within": t.within,
                "attributes": {a.name: a.type for a in t.attributes},
            }
            for t in o.usable()
        },
        "relations": {
            r.name: {
                "pairs": [list(p) for p in r.pairs],
                "attributes": {a.name: a.type for a in r.attributes},
            }
            for r in o.relations
            if r.status != "rejected"
        },
        "metadata": [m.model_dump() for m in o.metadata],
        "content": o.content.model_dump(),
    }


def pipeline(o: OntologyFile, head: str, digest: str) -> str:
    s = spec(o, digest)
    return "\n".join(
        [
            head,
            '"""Connects the ontology with the ingestion and the hybrid search of runic."""',
            "from __future__ import annotations",
            "",
            "from typing import Any",
            "",
            "import contentgraph as content",
            "",
            "from . import custom, models",
            "",
            "SPEC = content.Spec(",
            f"    name={o.id!r},",
            f"    version={o.version!r},",
            f"    hash={digest!r},",
            f"    main={o.main_type()!r},",
            *(f"    {k}={literal(v, 4)}," for k, v in s.items()),
            ")",
            "",
            "",
            "def create(driver: Any, *, embedder: content.Embedder, extractor: content.Extractor, **options: Any) -> content.GraphPipeline:",
            '    """The pipeline that reads documents into the graph. Run the migration first."""',
            "    pipeline = content.GraphPipeline(driver, SPEC, models.ALL, embedder=embedder, extractor=extractor, **options)",
            "    pipeline.bootstrap()",
            "    return custom.adjust(pipeline)",
            "",
            "",
            "def search(pipeline: content.GraphPipeline) -> content.HybridSearch:",
            '    """Hybrid search over passages, their neighbors and the graph."""',
            "    return content.HybridSearch(pipeline)",
            "",
        ]
    )


def migration(o: OntologyFile, head: str, digest: str) -> str:
    ranges = (
        [("Entity", p) for p in ("type", "method", "review")]
        + [("Chunk", p) for p in ("source", "kind", "page")]
        + [(n, "source") for n in ("ContentDocument", "ContentSection", "ContentPage")]
    )
    ranges += (
        [("ContentDocument", m.name) for m in o.metadata if "document" in m.applies_to]
        + [("Chunk", m.name) for m in o.metadata if "passage" in m.applies_to]
        + [(t.name, t.key) for t in o.usable() if t.key]
    )
    unique = [
        ("Entity", "canonical_key"),
        ("Chunk", "id"),
        ("ContentDocument", "id"),
        ("ContentSection", "id"),
        ("ContentPage", "id"),
    ]
    language = {
        "de": "german",
        "en": "english",
        "fr": "french",
        "es": "spanish",
        "it": "italian",
    }.get(o.content.language or (o.languages[0] if o.languages else ""))
    full = [
        ("Entity", ["name", "description", "alias_text"]),
        ("Chunk", ["text", "section_path"]),
    ]
    # create_constraint of runic already creates the range index on FalkorDB
    up = [f"    op.create_range_index({a!r}, {b!r})" for a, b in ranges] + [
        f'    op.create_constraint("UNIQUE", "NODE", {a!r}, [{b!r}])' for a, b in unique
    ]
    up += [
        f"    op.create_fulltext_index({a!r}, {', '.join(map(repr, p))}{f', language={language!r}' if language and a == 'Chunk' else ''})"
        for a, p in full
    ]
    down = (
        [
            f"    op.drop_fulltext_index({a!r}, {', '.join(map(repr, p))})"
            for a, p in full
        ]
        + [
            f'    op.drop_constraint("UNIQUE", "NODE", {a!r}, [{b!r}])'
            for a, b in unique
        ]
        + [f"    op.drop_range_index({a!r}, {b!r})" for a, b in [*unique, *ranges]]
    )
    return "\n".join(
        [
            head,
            f'"""Indexes for {o.id} {o.version}. The vector index depends on the embedding model, so the pipeline creates it."""',
            "from typing import Any",
            "",
            f"message = {'indexes for ' + o.id + ' ' + o.version!r}",
            f"revision = {digest[:12]!r}",
            "down_revision = None",
            "branch_labels: list[str] = []",
            "depends_on: list[str] = []",
            "irreversible = False",
            "snapshot = False",
            "",
            "",
            "def upgrade(op: Any) -> None:",
            *up,
            "",
            "",
            "def downgrade(op: Any) -> None:",
            *down,
            "",
        ]
    )


CUSTOM = '''"""Code of the project. The generator writes this file once and never changes it again."""
from __future__ import annotations

import contentgraph as content


def adjust(pipeline: content.GraphPipeline) -> content.GraphPipeline:
    """Change or extend the pipeline here, e.g. another way to name the subject of a document."""
    return pipeline
'''


def package(source: Path) -> dict[str, str]:
    o = load(source)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    head = f"# Generated from {source.name}, version {o.version}. Do not edit. Run the generator again after a change of the ontology."
    names = [
        *(t.name for t in o.types),
        *(camel(r.name) for r in o.relations),
        *STANDARD_CONTENT,
        "Thing",
        "Mention",
    ]
    if double := sorted({n for n in names if names.count(n) > 1}):
        raise ValueError(f"these class names would exist twice: {double}")
    files = {
        "__init__.py": f'{head}\n"""Graph of the ontology {o.id}."""\nfrom .pipeline import SPEC, create, search\n\n__all__ = ["SPEC", "create", "search"]\n',
        "models.py": models(o, head),
        "extraction.py": extraction(o, head),
        "pipeline.py": pipeline(o, head, digest),
        f"versions/{digest[:12]}_{o.id.replace('-', '_')}.py": migration(
            o, head, digest
        ),
        "ontology.lock.json": json.dumps(
            {
                "ontology": o.id,
                "version": o.version,
                "sha256": digest,
                "generator": GENERATOR,
            },
            indent=2,
        )
        + "\n",
    }
    for name, text in files.items():
        if name.endswith(".py"):
            ast.parse(text, name)
    return files


def main() -> int:
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    files = package(source)
    changed = [
        n
        for n, text in files.items()
        if not (target / n).exists() or (target / n).read_text() != text
    ]
    old = (
        [
            str(p.relative_to(target))
            for p in (target / "versions").glob("*.py")
            if str(p.relative_to(target)) not in files
        ]
        if target.exists()
        else []
    )
    if "--check" in sys.argv:
        print(
            f"{target}: "
            + (
                f"differs from the ontology in {changed}"
                if changed
                else "matches the ontology"
            )
        )
        return bool(changed)
    for name in changed:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_text(files[name])
    if not (target / "custom.py").exists():
        (target / "custom.py").write_text(CUSTOM)
    print(
        f"{target}: {len(changed)} files written"
        + (f", {len(old)} older migration kept" if old else "")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
