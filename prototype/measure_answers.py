"""Answers of the small model with different contexts from the generated hybrid search. The question, the labels and the scoring are the same as in load.py, so the numbers can be compared.

python measure_answers.py <run folder> <ontology> [name of one way, ...]"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import OntologyFile, load
from llm import TEXT, ask_all, obj
from load import ANSWER, LANGUAGE, found
from project import read, settings, spoken
from run_generated import build

WAYS = {
    "20 passages": {"k": 20, "each": 1, "before": 0, "after": 0},
    "20 passages, neighbors of the best 3": {
        "k": 20,
        "each": 1,
        "before": 1,
        "after": 1,
        "around": 3,
    },
    "20 passages, facts": {"k": 20, "each": 1, "before": 0, "after": 0, "facts": 60},
    "20 passages, neighbors of the best 3, facts": {
        "k": 20,
        "each": 1,
        "before": 1,
        "after": 1,
        "around": 3,
        "facts": 60,
    },
    "30 passages": {"k": 30, "each": 1, "before": 0, "after": 0},
    "10 passages, neighbors of the best 3, facts": {
        "k": 10,
        "each": 1,
        "before": 1,
        "after": 1,
        "around": 3,
        "facts": 60,
    },
}
WAYS |= {
    f"{name}, words of the model": {**how, "words": True} for name, how in WAYS.items()
}  # a first call of the model adds synonyms to the question


def more_words(run: Path, o: OntologyFile, cases: list[dict]) -> dict[str, str]:
    """The same call as in load.py, so its stored answers are used again."""
    subj, records = (
        json.loads((run / "subjects.json").read_text()),
        [json.loads(x) for x in (run / "evidence.jsonl").read_text().splitlines()],
    )
    project, asked = settings(run), [dict(c) for c in cases if c["set"] < 9]
    found(
        o,
        project,
        asked,
        sorted({v["name"] for v in subj.values()}),
        nodes={},
        languages=" and ".join(
            sorted({spoken(e, project) for e in records if e["use"]})
        ),
    )
    return {c["text"]: c["words"] for c in asked}


if __name__ == "__main__":
    run = Path(sys.argv[1])
    package, models, pipe, docs = build(run, Path(sys.argv[2]))
    for d in docs:
        pipe.ingest(d)
    search, cases = package.search(pipe), read(run, "questions.yaml")
    ways = {n: WAYS[n] for n in sys.argv[3:]} or WAYS
    words = (
        more_words(run, load(Path(sys.argv[2])), cases)
        if any(h.get("words") for h in ways.values())
        else {}
    )
    prompt = ANSWER.replace("{language}", LANGUAGE[settings(run)["language"]])

    def text(c: dict, how: dict) -> str:
        question = words.get(c["text"], c["text"]) if how.get("words") else c["text"]
        options = {k: v for k, v in how.items() if k != "words"}
        return search.search(question, **options).text()

    jobs = [(name, c, text(c, how)) for name, how in ways.items() for c in cases]
    answers = ask_all(
        [
            (
                prompt,
                obj(answer=TEXT, source=TEXT),
                f"Frage: {c['text']}\n\nFakten:\n{t}",
            )
            for _, c, t in jobs
        ],
        int(os.environ.get("WORKERS", "12")),
    )
    out: list[dict[str, Any]] = [
        {
            "way": n,
            "text": c["text"],
            "set": c.get("set"),
            "chars": len(t),
            "in_context": all(re.search(p, t, re.I) for p in c["expect"]),
            "answer": (a or {}).get("answer", ""),
            "right": bool(a)
            and "nicht enthalten" not in a["answer"].lower()[:40]
            and all(re.search(p, a["answer"], re.I) for p in c["expect"]),
        }
        for (n, c, t), a in zip(jobs, answers, strict=False)
    ]
    (run / "context-answers.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1)
    )
    for n in ways:
        rows = [x for x in out if x["way"] == n]
        print(
            f"{run.name} {n}: right {sum(x['right'] for x in rows)} of {len(rows)}, in the context {sum(x['in_context'] for x in rows)}, mean length {sum(x['chars'] for x in rows) // len(rows)}"
        )
