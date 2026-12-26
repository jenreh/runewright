"""Which context finds the answers? Compares meaning, words and both, and what the graph adds around the hits. No model is called.

python measure_context.py <run folder> <ontology>

A question counts as found if the context holds every expected part of the answer. Longer contexts always find more, so the mean length stands next to each number."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from project import read
from run_generated import build

run = Path(sys.argv[1])
package, models, pipe, docs = build(run, Path(sys.argv[2]))
for d in docs:
    pipe.ingest(d)
search = package.search(pipe)
cases = read(run, "questions.yaml")
pipe.embedder.matrix(
    [c["text"] for c in cases]
)  # all at once, because each call of the model takes a second to start
out = {}


def tally(name: str, k: int, **how) -> None:
    how = {"before": 0, "after": 0, **how}
    got = [search.search(c["text"], k, **how) for c in cases]
    texts = [g.text() for g in got]
    found = [
        all(re.search(p, t) for p in c["expect"])
        for c, t in zip(cases, texts, strict=False)
    ]
    out[f"{name}|{k}"] = {
        "found": sum(found),
        "of": len(cases),
        "chars": sum(map(len, texts)) // len(texts),
        "passages": round(sum(len(g.passages) for g in got) / len(got), 1),
        "which": [c["text"] for c, f in zip(cases, found, strict=False) if f],
    }


near = {"before": 1, "after": 1}
for k in (5, 10, 20, 30):
    tally("both", k)
    tally("both, each document first", k, each=1)
for k in (10, 20, 30):
    tally("meaning", k, way="meaning")
    tally("words", k, way="words")
for k in (10, 20):
    tally("each, neighbors of all", k, each=1, **near)
    tally("each, neighbors of the best 3", k, each=1, **near, around=3)
    tally("each, page of the best 3", k, each=1, page=True, around=3)
    tally("each, chapter of the best 3", k, each=1, chapter=True, around=3)
    tally("each, facts", k, each=1, facts=60)
    tally("each, neighbors of the best 3, facts", k, each=1, **near, around=3, facts=60)
(run / "context.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
