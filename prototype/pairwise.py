"""The first design of the concept, kept as evidence: compare each kind with its neighbours and merge only what is the same. It left 67 of 70 kinds."""

import json
import sys
from pathlib import Path

from consolidate import line, load_kinds
from llm import ask_every, obj, one_of

cands = [
    json.loads(x)
    for x in Path(sys.argv[1], "candidates.jsonl").read_text().splitlines()
]
K = load_kinds(cands)
top = sorted(K, key=lambda k: (-len(K[k]["docs"]), -K[k]["n"]))[:70]


def g(s: str) -> set[str]:
    return {s[i : i + 3] for i in range(len(s) - 2)}


def sim(a: str, b: str) -> float:
    ga, gb = g(f" {a} "), g(f" {b} ")
    na, nb = set(map(str.lower, K[a]["names"])), set(map(str.lower, K[b]["names"]))
    return len(ga & gb) / len(ga | gb) + 2 * len(na & nb) / max(
        1, min(len(na), len(nb))
    )


pairs = {
    tuple(sorted((a, b)))
    for a in top
    for b in sorted((x for x in top if x != a), key=lambda x: -sim(a, x))[:3]
}
P = "You compare two candidate kinds for the entity types of a knowledge graph. Decide whether A and B are the same kind of thing."
S = obj(
    answer=one_of("same", "a_is_a_kind_of_b", "b_is_a_kind_of_a", "different", "unsure")
)
pl = sorted(pairs)
jobs = [
    (P, S, f"A: {line(x, K[x])}\nB: {line(y, K[y])}")
    for a, b in pl
    for x, y in ((a, b), (b, a))
]
R = ask_every(jobs, 16)
flip = {"a_is_a_kind_of_b": "b_is_a_kind_of_a", "b_is_a_kind_of_a": "a_is_a_kind_of_b"}
par = {k: k for k in top}


def f(x: str) -> str:
    while par[x] != x:
        x = par[x]
    return x


same = kind = dis = 0
for i, (a, b) in enumerate(pl):
    u, v = R[2 * i]["answer"], R[2 * i + 1]["answer"]
    v = flip.get(v, v)
    if u != v:
        dis += 1
    elif u == "same":
        same += 1
        par[f(a)] = f(b)
    elif u in flip:
        kind += 1
print(
    "candidates",
    len(top),
    "pairs",
    len(pl),
    "same",
    same,
    "kind of",
    kind,
    "order changed the answer",
    dis,
    "-> types left",
    len({f(k) for k in top}),
)
