"""Draw a random sample of extracted facts with their source text, so that a person can judge them.

python sample.py <folder> <how many relations> <how many things> [seed]
"""

import json
import random
import sys
from pathlib import Path

folder, relations, things = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 7)
evidence = {e["id"]: e for e in map(json.loads, (folder / "evidence.jsonl").open())}
records = [json.loads(line) for line in (folder / "extracted-all.jsonl").open()]


def around(text: str, *words: str, width: int = 260) -> str:
    """The part of the source in which the most of these words occur."""
    flat = " ".join(text.split())
    if len(flat) <= width:
        return flat
    starts = range(0, len(flat), 40)

    def score(s: int) -> int:
        part = flat[s : s + width].lower()
        return sum(w.lower()[:18] in part for w in words if w)

    return flat[(best := max(starts, key=score)) : best + width]


R = [(x, r) for x in records for r in x["relations"]]
T = [(x, e) for x in records for e in x["entities"]]
print(f"{len(R)} relations and {len(T)} things in {len(records)} records")
for n, (x, r) in enumerate(rng.sample(R, relations), 1):
    print(
        f"\nR{n} [{x['document']} p{x['page']} {x['record']}] {r['source']} --{r['rel_type']}--> {r['target']}"
    )
    print(
        "    ",
        around(
            evidence[x["evidence"]]["text"],
            r["source"],
            r["target"],
            r.get("quote", "")[:40],
        ),
    )
for n, (x, e) in enumerate(rng.sample(T, things), 1):
    print(
        f"\nT{n} [{x['document']} p{x['page']} {x['record']}] {e['type']}: {e['name']} | value {e.get('value', '')!r} | {e.get('attributes', {})}"
    )
    print(
        "    ",
        around(evidence[x["evidence"]]["text"], e["name"], e.get("value", "")[:20]),
    )
