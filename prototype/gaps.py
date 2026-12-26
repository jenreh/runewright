"""Step 4, second check. Looks at the filled graph for gaps in the ontology: things without a relation and values without an attribute."""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import load  # noqa: E402

if __name__ == "__main__":
    graph, o = (
        json.loads((Path(sys.argv[1]) / "graph.json").read_text()),
        load(sys.argv[2]),
    )
    nodes, linked = graph["nodes"], {k for e in graph["edges"] for k in (e[0], e[2])}
    attrs = {t.name: {a.name for a in t.attributes} for t in o.usable()}
    print(
        "things without a relation:",
        f"{sum(k not in linked for k in nodes) / len(nodes):.0%} of {len(nodes)}",
    )
    for t in attrs:
        mine = [k for k in nodes if nodes[k]["type"] == t]
        free = [k for k in mine if k not in linked]
        tables = sum(" | " in s[2] for k in free for s in nodes[k]["seen"][:1])
        print(
            f"  {t:14}{len(free):4} of {len(mine):4} {len(free) / max(1, len(mine)):4.0%}, {tables} from tables, e.g. {[nodes[k]['name'][:26] for k in free[:6]]}"
        )
    lost: dict[tuple, Counter] = defaultdict(Counter)
    for n in nodes.values():
        for p, v in n["props"].items():
            if p not in attrs[n["type"]]:
                lost[(n["type"], p)][f"{n['name'][:24]} = {v[:30]}"] += 1
    print("values that have no attribute in the ontology:")
    for (t, p), v in sorted(lost.items(), key=lambda x: -len(x[1])):
        print(f"  {t}.{p}: {len(v)}, e.g. {list(v)[:4]}")
