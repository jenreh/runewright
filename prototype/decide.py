"""Workshop step. Applies logged decisions to an ontology file and checks the result again."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import OntologyFile  # noqa: E402


def apply(doc: dict, d: dict) -> None:
    items = doc[d["list"]]
    key = "id" if d["list"] == "questions" else "name"
    if d["action"] == "set":
        next(x for x in items if x[key] == d["item"])[d["field"]] = d["value"]
    elif d["action"] == "add":
        items.append(d["value"])
    elif d["action"] == "add_attribute":
        next(x for x in items if x[key] == d["item"]).setdefault(
            "attributes", []
        ).append(d["value"])
    elif d["action"] == "remove":
        doc[d["list"]] = [x for x in items if x[key] != d["item"]]
    else:
        raise ValueError(d["action"])


if __name__ == "__main__":
    source, decisions, version, target = sys.argv[1:]
    doc = yaml.safe_load(Path(source).read_text())
    log = [json.loads(x) for x in Path(decisions).read_text().splitlines() if x]
    for d in log:
        apply(doc, d)
    doc["version"] = version
    OntologyFile.model_validate(doc)
    head = f"# Drafted by the small model with prototype/draft.py, then changed by the logged decisions in {Path(decisions).name}.\n# No customer has confirmed this file, so the status of every item is proposed.\n"
    Path(target).write_text(
        head + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=220)
    )
    print(
        "valid:",
        len(doc["types"]),
        "types,",
        len(doc["relations"]),
        "relations,",
        len(log),
        "decisions, version",
        version,
    )
