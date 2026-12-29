"""Checks the generator and the content layer with invented texts. No model is called.

.venv/bin/python test_generated.py"""

from __future__ import annotations

import ast
import hashlib
import importlib
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import yaml
from redislite import FalkorDB
from runic.migrate.adapters.falkordb import FalkorDBAdapter
from runic.migrate.operations import GraphOperations
from runic.ogm import Session
from runic.ogm.driver.falkordb import FalkorDBDriver

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import contentgraph as content
import generate

work = Path(tempfile.mkdtemp())
sys.path.insert(0, str(work))
YAML = HERE.parent / "examples" / "pump-station.ontology.yaml"
bad = 0


def check(name: str, got: object, want: object) -> None:
    global bad
    bad += got != want
    print(
        f"{'ok  ' if got == want else 'FAIL'} {name}"
        + ("" if got == want else f": {got!r} in place of {want!r}")
    )


class WordVectors:
    """A tiny embedder: each word has a fixed place in the vector."""

    size, mode = 64, "words"

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * self.size
            for w in t.lower().split():
                v[
                    int(
                        hashlib.md5(
                            w.strip(".,?").encode(), usedforsecurity=False
                        ).hexdigest(),
                        16,
                    )
                    % self.size
                ] += 1
            out.append(v)
        return out

    def embed(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]


def found(entities: list[tuple], relations: Sequence[tuple] = ()) -> dict:
    return {
        "entities": [
            {"name": n, "type": t, "quote": q, "attributes": a}
            for n, t, q, a in entities
        ],
        "relations": [
            dict(
                zip(
                    (
                        "source",
                        "source_type",
                        "rel_type",
                        "target",
                        "target_type",
                        "quote",
                    ),
                    r,
                    strict=False,
                )
            )
            for r in relations
        ],
    }


FACTS = {
    "P-101 stands in hall 3. Its nominal pressure is 16 bar.": found(
        [
            (
                "P-101",
                "Equipment",
                "P-101 stands in hall 3",
                {"nominal_pressure": "16 bar"},
            ),
            ("hall 3", "Room", "hall 3", {}),
        ],
        [
            (
                "P-101",
                "Equipment",
                "LOCATED_IN",
                "hall 3",
                "Room",
                "P-101 stands in hall 3",
            )
        ],
    ),
    "The impeller of P-101 is made of bronze.": found(
        [
            ("impeller", "Component", "impeller of P-101", {"diameter": "large"}),
            ("bronze", "Material", "bronze", {}),
            ("Friday", "Other", "Friday", {}),
        ],
        [
            (
                "impeller",
                "Component",
                "PART_OF",
                "P-101",
                "Equipment",
                "impeller of P-101",
            ),
            (
                "bronze",
                "Material",
                "MADE_OF",
                "impeller",
                "Component",
                "made of bronze",
            ),
        ],
    ),
    "P-101 is in hall 3 since the last repair.": found(
        [],
        [("P-101", "Equipment", "LOCATED_IN", "hall 3", "Room", "P-101 is in hall 3")],
    ),
}

# 1. Generate
target = work / "pump_station"


def run(*more: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-W", "ignore", HERE / "generate.py", YAML, target, *more],
        capture_output=True,
        text=True,
        check=False,
    )


check("the package is generated", run().returncode, 0)
(target / "custom.py").write_text((target / "custom.py").read_text() + "\nMINE = 1\n")
run()
check(
    "own code in custom.py stays",
    "MINE = 1" in (target / "custom.py").read_text(),
    True,
)
check("--check accepts the files", run("--check").returncode, 0)
(target / "models.py").write_text((target / "models.py").read_text() + "# changed\n")
check("--check finds a changed file", run("--check").returncode, 1)
run()

# 2. Hostile and wrong ontology files
raw = yaml.safe_load(YAML.read_text())
raw["types"][0]["definition"] = 'A machine.""" \nimport os; os.abort()\n"""'
raw["types"][0]["attributes"][1]["unit"] = "bar\nimport os; os.abort()"
(work / "hostile.yaml").write_text(yaml.safe_dump(raw))
files = generate.package(work / "hostile.yaml")
calls, loaded = set(), set()
for text in (t for n, t in files.items() if n.endswith(".py")):
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Call):
            calls.add(ast.unparse(node.func).split(".")[0])
        loaded |= (
            {a.name for a in node.names}
            if isinstance(node, ast.Import)
            else {node.module or "."}
            if isinstance(node, ast.ImportFrom)
            else set()
        )
check(
    "text from the ontology does not become a call",
    calls,
    {"content", "ogm", "op", "custom", "pipeline", "ConfigDict"},
)
check(
    "text from the ontology does not become an import",
    loaded,
    {
        "__future__",
        "typing",
        "datetime",
        "pydantic",
        "contentgraph",
        "runic",
        ".",
        "pipeline",
    },
)
check(
    "the text is still there as a description",
    "import os; os.abort()" in files["models.py"],
    True,
)
for what, change in {
    "a type with a name of the content layer": lambda r: r["types"][0].update(
        name="Chunk"
    ),
    "a relation with a name of the content layer": lambda r: r["relations"][0].update(
        name="HAS_PAGE"
    ),
    "an attribute that runic sets itself": lambda r: r["types"][0]["attributes"][
        0
    ].update(name="confidence"),
    "an attribute that is a Python word": lambda r: r["types"][0]["attributes"][
        0
    ].update(name="class"),
}.items():
    wrong = yaml.safe_load(YAML.read_text())
    change(wrong)
    (work / "wrong.yaml").write_text(yaml.safe_dump(wrong))
    try:
        generate.package(work / "wrong.yaml")
        check(f"rejects {what}", "accepted", "rejected")
    except ValueError:
        check(f"rejects {what}", True, True)

# 3. Build the graph with the generated package
package, models = (
    importlib.import_module("pump_station"),
    importlib.import_module("pump_station.models"),
)
db = FalkorDB(protocol=2)
driver = FalkorDBDriver(db.select_graph("test"), db=db)
step = next((target / "versions").glob("*.py"))
moves = {}
exec(compile(step.read_text(), str(step), "exec"), moves)  # noqa: S102
moves["upgrade"](GraphOperations(FalkorDBAdapter(db, db.select_graph("test"))))
pipe = package.create(
    driver,
    embedder=WordVectors(),
    extractor=lambda block, doc: FACTS.get(block.text),
    subject=lambda doc: {"name": "P-101", "aliases": []},
    model="none",
)
B = content.Block
manual = content.ParsedDocument(
    source="a.pdf",
    title="Manual P-101",
    language="en",
    metadata={"customer": "North", "valid_from": "2026-01-31", "color": "red"},
    blocks=[
        B(text="This manual is for trained staff.", headings=["1 General"], page=1),
        B(
            text="P-101 stands in hall 3. Its nominal pressure is 16 bar.",
            headings=["2 Setup"],
            page=2,
        ),
        B(text="Check the level of the floor first.", headings=["2.1 Floor"], page=2),
        B(
            text="The impeller of P-101 is made of bronze.",
            headings=["2.1 Floor"],
            page=3,
        ),
    ],
)
note = content.ParsedDocument(
    source="b.docx",
    title="Note",
    language="en",
    metadata={"customer": "South"},
    blocks=[B(text="P-101 is in hall 3 since the last repair.", headings=["Repair"])],
)
first = pipe.ingest(manual)
pipe.ingest(note)
check("nothing in the graph lacks its content", set(pipe.check().values()), {0})
check(
    "what was left out is reported",
    sorted({r for r, _ in first.left_out}),
    [
        "metadata that the ontology does not name, or with a wrong type",
        "relation that the ontology does not allow",
        "type Other",
        "value that does not fit Component.diameter",
    ],
)
check(
    "the same document is not read twice", pipe.ingest(manual).written, {"unchanged": 1}
)

with Session(driver) as s:
    pump = s.get(models.Equipment, "Equipment:p 101")
    assert pump is not None
    check("typed attribute", pump.nominal_pressure, 16.0)
    check(
        "metadata of a thing",
        (pump.method, pump.review, pump.ontology_version, bool(pump.created_at)),
        ("model", "open", "0.4.0", True),
    )
    check(
        "a thing leads to its passages",
        sorted(c.id.split("-")[1] + " " + c.source for c in pump.passages),
        ["c0 b.docx", "c1 a.pdf", "c3 a.pdf"],
    )
    check(
        "a passage has a page, a section path and an embedding",
        [
            (c.page, c.section_path, len(c.embedding))
            for c in pump.passages
            if c.page == 3
        ],
        [(3, "2 Setup > 2.1 Floor", 64)],
    )
    room = pump.located_in[0]
    check(
        "a child type also has the label of its parent",
        (type(room).__name__, isinstance(room, models.Place)),
        ("Room", True),
    )
    check(
        "typed query for the parent",
        driver.execute("MATCH (p:Place) RETURN p.name", {}).rows,
        [["hall 3"]],
    )
    middle = next(c for c in pump.passages if c.page == 2)
    check(
        "previous and next passage",
        (middle.previous.text[:11], middle.following.text[:11]),
        ("This manual", "Check the l"),
    )
    d = s.get(models.ContentDocument, "d" + hashlib.sha256(b"a.pdf").hexdigest()[:12])
    assert d is not None
    check(
        "metadata of the project is typed",
        (
            d.customer,
            d.valid_from in (date(2026, 1, 31), "2026-01-31"),
            middle.customer,
        ),
        ("North", True, "North"),
    )
    check(
        "chapters",
        [
            (x.title, [y.title for y in x.sections])
            for x in sorted(d.sections, key=lambda x: x.seq)
        ],
        [("1 General", []), ("2 Setup", ["2.1 Floor"])],
    )
rel = driver.execute(
    "MATCH (:Equipment)-[r:LOCATED_IN]->(:Room) RETURN r.documents, size(r.sources), r.quotes, r.review",
    {},
).rows[0]
check(
    "a relation keeps both sources with quotes",
    [sorted(rel[0]), rel[1], len(rel[2]), rel[3]],
    [["a.pdf", "b.docx"], 2, 2, "open"],
)

# 4. Search
search = package.search(pipe)
got = search.search("What is the impeller made of?", 1, facts=5)
check(
    "search finds the passage and its neighbor",
    [p["page"] for p in got.passages],
    [2, 3],
)
check(
    "the graph adds facts of the hit",
    "Component impeller PART_OF Equipment P-101 [a.pdf]" in got.facts,
    True,
)
check(
    "a page brings its other passages",
    len(search.search("nominal pressure", 1, before=0, after=0, page=True).passages),
    2,
)
check(
    "a filter by metadata",
    {
        p["source"]
        for p in search.search(
            "P-101 hall", 5, only={"customer": "South"}, before=0, after=0
        ).passages
    },
    {"b.docx"},
)
try:
    search.find("x", only={"customer = 1 OR 1": 1})
    check("an unknown filter is refused", "accepted", "refused")
except ValueError:
    check("an unknown filter is refused", True, True)

# 5. Replace and remove
manual.blocks[1].text = "P-101 was moved."
pipe.ingest(manual)
rel = driver.execute(
    "MATCH (:Equipment)-[r:LOCATED_IN]->(:Room) RETURN r.documents, size(r.sources), size(r.quotes)",
    {},
).rows
check("after a new version only the other source is left", rel, [[["b.docx"], 1, 1]])
pipe.remove("b.docx")
check(
    "a fact without a source is gone",
    driver.execute("MATCH ()-[r:LOCATED_IN]->() RETURN count(r)", {}).rows,
    [[0]],
)
check("still nothing without its content", set(pipe.check().values()), {0})
moves["downgrade"](GraphOperations(FalkorDBAdapter(db, db.select_graph("test"))))
print("all checks passed" if not bad else f"{bad} checks failed")
raise SystemExit(bool(bad))
