"""Step 4, measures. Reads extracted-*.jsonl and compares the values with the limits of the concept."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from consolidate import norm
from project import read


def names(rows: list[dict], subj: dict) -> dict[tuple, Counter]:
    out: dict[tuple, Counter] = defaultdict(Counter)
    for x in rows:
        for e in x["entities"]:
            out[(x["document"], norm(e["name"]))][e["type"]] += 1
    return out


def recall(rows: list[dict], marks: dict) -> tuple[float, int, int, list[str]]:
    """Every passage counts the same, so one long table cannot decide the result."""
    hit = total = 0
    shares: dict[tuple, list[bool]] = defaultdict(list)
    missed: Counter = Counter()
    for x in rows:
        if (key := x["evidence"][-6:]) not in marks:
            continue
        for m in marks[key]:
            name, types, value = [*(p.strip() for p in m.split(" | ")), ""][:3]
            ok = any(
                re.search(name, norm(e["name"]))
                and e["type"] in types.split()
                and re.search(value, e.get("value") or "")
                for e in x["entities"]
            )
            hit, total = hit + ok, total + 1
            shares[(key, x["run"])].append(ok)
            if not ok:
                missed[
                    f"{key} {m} got {[(e['name'][:25], e['type'], e.get('value', '')[:15]) for e in x['entities'] if re.search(name, norm(e['name']))][:2]}"
                ] += 1
    return (
        sum(sum(v) / len(v) for v in shares.values()) / max(1, len(shares)),
        hit,
        total,
        [f"{n}x {m}" for m, n in missed.most_common()],
    )


def joined(rows: list[dict], runs: set[int]) -> list[dict]:
    """Read the runs as one, so a thing counts if any of them found it."""
    out: dict[str, dict] = {}
    for x in rows:
        if x["run"] in runs:
            out.setdefault(x["evidence"], x | {"run": 0, "entities": []})[
                "entities"
            ] += x["entities"]
    return list(out.values())


if __name__ == "__main__":
    folder, part = Path(sys.argv[1]), sys.argv[2]
    rows = [
        json.loads(x)
        for x in (folder / f"extracted-{part}.jsonl").read_text().splitlines()
    ]
    subj = json.loads((folder / "subjects.json").read_text())
    groups = read(folder, "marked.yaml")
    marks = groups.get(part) or groups["first"]
    n = names(rows, subj)
    several = {k: v for k, v in n.items() if sum(v.values()) > 1}
    ents = sum(len(x["entities"]) for x in rows)
    rels = sum(len(x["relations"]) for x in rows if x["record"] != "table")
    prose = [x for x in rows if x["record"] != "table"]
    dropped, wrong = (
        sum(x["dropped"] for x in rows),
        sum(x["wrong_pairs"] for x in rows),
    )
    said = (
        sum(len(x["entities"]) + len(x["relations"]) for x in prose) + dropped + wrong
    )
    print(
        f"{part}: {len({x['evidence'] for x in rows})} records, {len({x['run'] for x in rows})} runs, {ents} entities, {sum(len(x['relations']) for x in rows)} relations, failed {sum(x.get('failed', False) for x in rows)}"
    )

    def line(t: str, v: object, limit: str, ok: bool) -> None:
        print(f"  {t:<34}{v:>8}   limit {limit:<8}{'ok' if ok else 'NOT MET'}")

    same = sum(max(v.values()) for v in several.values()) / sum(
        sum(v.values()) for v in several.values()
    )
    line("same name, same type", f"{same:.1%}", ">= 95%", same >= 0.95)
    split = sum(len(v) for v in n.values()) / len(n)
    line("nodes per thing", f"{split:.3f}", "<= 1.05", split <= 1.05)
    a = rels / max(1, rels + wrong)
    line("allowed relations", f"{a:.1%}", ">= 95%", a >= 0.95)
    q = 1 - dropped / said
    line("exact quotes", f"{q:.1%}", ">= 98%", q >= 0.98)
    o = sum(e["type"] == "Other" for x in rows for e in x["entities"]) / ents
    line("Other", f"{o:.1%}", "<= 10%", o <= 0.10)
    r, hit, total, missed = recall(rows, marks)
    if total:
        line("marked things found, per passage", f"{r:.1%}", ">= 90%", r >= 0.90)
        empty = [
            x
            for x in rows
            if x["evidence"][-6:] in marks and not marks[x["evidence"][-6:]]
        ]
        print(
            f"  {hit} of {total} marks ({hit / total:.1%}); passages without content: {sum(bool(x['entities']) for x in empty)} of {len(empty)} produced something"
        )
        if (
            len(runs := sorted({x["run"] for x in rows})) > 1
        ):  # what two readings of the same passage find together
            pairs = [(i, j) for i in runs for j in runs if i < j]
            both = [recall(joined(rows, {i, j}), marks)[0] for i, j in pairs]
            line(
                "found by two readings together",
                f"{sum(both) / len(both):.1%}",
                ">= 90%",
                sum(both) / len(both) >= 0.90,
            )
        print("  missed:", *missed[:14], sep="\n    ")
    print(
        "  types",
        dict(Counter(e["type"] for x in rows for e in x["entities"]).most_common()),
    )
    print(
        "  relations",
        dict(
            Counter(e["rel_type"] for x in rows for e in x["relations"]).most_common()
        ),
    )
    print(
        "  split",
        [
            (k[1][:32], dict(v))
            for k, v in sorted(
                several.items(),
                key=lambda kv: -(sum(kv[1].values()) - max(kv[1].values())),
            )
            if len(v) > 1
        ][:16],
    )
    print(
        "  other",
        Counter(
            e["name"][:30] for x in rows for e in x["entities"] if e["type"] == "Other"
        ).most_common(14),
    )
