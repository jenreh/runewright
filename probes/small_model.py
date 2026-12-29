"""How consistently does Haiku 5.5 apply an ontology? Ten invented sentences, four prompts, three runs each.

Needs a signed-in `claude` command and a runic checkout. About 120 short calls (about $0.07 at list price).
    RUNIC=../../runic uv run --with pyyaml --with pydantic python small_model.py
"""

import json
import os
import subprocess
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compile_ontology import load

HERE = Path(__file__).parent
SRC = (Path(os.environ["RUNIC"]) / "runic/rag/adapters/extraction.py").read_text()
RUNIC_PROMPT = eval("(" + SRC.split("_SYSTEM_PROMPT = (")[1].split("\n)\n")[0] + ")")  # noqa: S307 - own repository
MODEL, RUNS = "claude-haiku-5-5", 3
TEXT = [
    "The feed pump P-101 is mounted on skid S-200. It is driven by motor M-101 and stands in the pump room.",
    "P-101 delivers 45 m3/h at 16 bar. The impeller is made of 1.4408 and must comply with ISO 5199.",
    "Drawing 4711-03 shows the bearing housing and the mechanical seal of P-101.",
    "Before replacing the mechanical seal, switch off M-101 and close the pump room.",
    "Skid S-200 was delivered to the pump room in March. The bearing housing arrived damaged.",
    "ISO 5199 requires a minimum life of 17,500 hours for the bearing housing and 25,000 hours for the mechanical seal.",
    "The spare parts list for S-200 names the impeller, the mechanical seal and M-101 as critical.",
    "According to drawing 4711-03 the impeller has a diameter of 210 mm. Material 1.4408 is mandatory.",
    "The pump room must stay below 40 degrees because of M-101. S-200 has a drip tray made of 1.4408.",
    "The acceptance test follows ISO 5199. Drawing 4711-03 is part of the documentation of S-200.",
]
THINGS = {  # exact names that count as the same thing
    "P-101": ["p-101", "feed pump p-101", "feed pump", "pump p-101"],
    "S-200": ["s-200", "skid s-200"],
    "M-101": ["m-101", "motor m-101"],
    "pump room": ["pump room", "the pump room"],
    "impeller": ["impeller"],
    "1.4408": ["1.4408", "material 1.4408"],
    "ISO 5199": ["iso 5199"],
    "4711-03": ["4711-03", "drawing 4711-03"],
    "bearing housing": ["bearing housing"],
    "mechanical seal": ["mechanical seal"],
}
ALIAS = {a: k for k, v in THINGS.items() for a in v}
TYPES = [
    "Component",
    "Equipment",
    "Assembly",
    "Product",
    "Material",
    "Document",
    "Location",
    "Requirement",
]
DEF = {
    "Component": "a single part that is built into a machine and has no tag number of its own. Example: coupling guard. Not a machine.",
    "Equipment": "one machine with its own tag number. Example: gearbox GB-7. Not a part inside a machine.",
    "Assembly": "a frame or unit that carries several machines. Example: test bench TB-4.",
    "Product": "something the company sells, named by its catalogue name. Example: HydroMax series.",
    "Material": "what a part is made of, often a material number. Example: S235JR.",
    "Document": "a drawing, manual or report. Example: drawing 0815-01. Not a standard.",
    "Location": "a room, hall or site. Example: hall 7.",
    "Requirement": "a standard or rule that must be met. Example: EN 10204.",
}
RELS = {
    "PART_OF": ("Component Equipment", "Assembly Equipment"),
    "DRIVEN_BY": ("Equipment", "Equipment"),
    "LOCATED_IN": ("Equipment Assembly", "Location"),
    "MADE_OF": ("Component Equipment Assembly", "Material"),
    "DOCUMENTED_IN": ("Component Equipment Assembly", "Document"),
    "MUST_MEET": ("Component Equipment Assembly", "Requirement"),
}


def schema(types: list[str], rels: list[str] | None, quote: bool = False) -> dict:
    def obj(p: dict) -> dict:
        return {
            "type": "object",
            "properties": p,
            "required": list(p),
            "additionalProperties": False,
        }

    s = {"type": "string"}
    ent = {"name": s, "type": {**s, "enum": types}} | (
        {"quote": s} if quote else {"description": s}
    )
    rel = {"source": s, "target": s, "rel_type": {**s, "enum": rels} if rels else s} | (
        {"quote": s} if quote else {}
    )
    return obj(
        {
            "entities": {"type": "array", "items": obj(ent)},
            "relations": {"type": "array", "items": obj(rel)},
        }
    )


def described(merge: bool) -> tuple[str, dict, dict[str, set]]:
    types = [t for t in TYPES if not (merge and t == "Assembly")]
    text = dict(DEF) | (
        {
            "Equipment": "a machine, or a frame that carries machines, with its own tag number. Example: gearbox GB-7. Not a part inside a machine."
        }
        if merge
        else {}
    )
    pairs = {
        r: {(a, b) for a in s.split() for b in t.split() if {a, b} <= set(types)}
        for r, (s, t) in RELS.items()
    }
    lines = (
        ["", "Entity types:"]
        + [f"- {t}: {text[t]}" for t in types]
        + ["", "Allowed relations (source -> target). Use no others:"]
    )
    lines += [
        f"- {r}: " + "; ".join(f"{a} -> {b}" for a, b in sorted(p))
        for r, p in pairs.items()
    ]
    return RUNIC_PROMPT + "\n".join(lines), schema(types, list(pairs)), pairs


FILE = load(HERE.parent / "examples/pump-station.ontology.yaml")
FILE_PROMPT = (
    "Read the text and list the things it names and the relations between them.\n- Use the shortest exact name from the text.\n"
    "- `quote` is a short passage copied exactly from the text.\n- Only list relations between things you also listed.\n- If nothing fits, return empty lists.\n\n"
    + FILE.card()
)
CASES = {
    "1 names only (runic 0.8.0)": (RUNIC_PROMPT, schema(TYPES, None), {}),
    "2 plus definitions, closed relations": described(False),
    "3 plus Equipment and Assembly merged": described(True),
    "4 compiled example file": (
        FILE_PROMPT,
        FILE.answer_schema(),
        {r.name: set(r.pairs) for r in FILE.relations},
    ),
}


def call(job: tuple[str, int, int]) -> tuple:
    case, run, i = job
    prompt, sch, _ = CASES[case]
    cmd = [
        "claude",
        "-p",
        "--model",
        MODEL,
        "--system-prompt",
        prompt,
        "--json-schema",
        json.dumps(sch),
        "--output-format",
        "json",
        "--tools",
        "",
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--no-session-persistence",
    ]
    out = json.loads(
        subprocess.run(
            cmd, input=TEXT[i], capture_output=True, text=True, timeout=90, check=False
        ).stdout
    )
    return case, run, i, out.get("structured_output"), out.get("total_cost_usd", 0)


if __name__ == "__main__":
    start = time.time()
    jobs = [(c, r, i) for c in CASES for r in range(RUNS) for i in range(len(TEXT))]
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(call, jobs))
    (HERE / "small_model_raw.json").write_text(json.dumps(results, indent=1))
    for case, (_, _, pairs) in CASES.items():
        for run in range(RUNS):
            types, nodes, names, fit, total, quotes, exact, other = (
                defaultdict(Counter),
                set(),
                set(),
                0,
                0,
                0,
                0,
                0,
            )
            for c, r, i, out, _ in results:
                if (c, r) != (case, run) or not out:
                    continue
                found = {}
                for e in out["entities"]:
                    key = ALIAS.get(e["name"].lower().strip())
                    found[e["name"]] = e["type"]
                    nodes.add((e["type"], key or e["name"].lower()))
                    other += e["type"] == "Other"
                    if key:
                        types[key][e["type"]] += 1
                for x in out["relations"]:
                    names.add(x["rel_type"])
                    total += 1
                    fit += (
                        found.get(x["source"]),
                        found.get(x["target"]),
                    ) in pairs.get(x["rel_type"], ())
                for x in [*out["entities"], *out["relations"]]:
                    if "quote" in x:
                        quotes += 1
                        exact += x["quote"].strip() in TEXT[i]
            m = sum(sum(v.values()) for v in types.values())
            same = sum(max(v.values()) for v in types.values())
            print(
                f"{case} | run {run + 1} | things {len(types)} nodes {sum(map(len, types.values()))} | same type {same}/{m} | all nodes {len(nodes)} | "
                f"relation names {len(names)} | relations {total}, allowed {fit} | exact quotes {exact}/{quotes} | Other {other} | split {[k for k, v in types.items() if len(v) > 1]}"
            )
    print(
        f"failed {sum(not r[3] for r in results)} of {len(results)}, cost ${sum(r[4] for r in results):.3f}, {time.time() - start:.0f} s"
    )
