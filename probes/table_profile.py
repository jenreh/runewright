"""Can Haiku 5.5 describe a large table from its column profiles alone? Three invented German tables, no rows sent.

Needs a signed-in `claude` command. Nine short calls.
    python3 table_profile.py
"""

import json
import random
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

random.seed(7)
N = 5000
rooms = [f"0.{i:02d}" for i in range(1, 41)]
mats = ["1.4408", "1.4301", "S235JR", "EN-GJL-250"]
tags = [f"P-{i}" for i in range(1000, 1000 + N)]
T = {}
T["pumpenliste"] = {
    "Pos.": list(range(1, N + 1)),
    "KKS": tags,
    "Benennung": [
        random.choice(["Speisepumpe", "Dosierpumpe", "Kuehlwasserpumpe"]) for _ in tags
    ],
    "Nenndruck [bar]": [random.choice([6, 10, 16, 25]) for _ in tags],
    "Q max": [f"{random.randint(5, 90)} m3/h" for _ in tags],
    "Werkstoff": [random.choice(mats) for _ in tags],
    "Raum-Nr.": [random.choice(rooms) for _ in tags],
    "Zeichnung": [f"4711-{random.randint(1, 99):02d}" for _ in tags],
    "Bem.": [random.choice(["", "", "siehe Blatt 2"]) for _ in tags],
}
T["raumbuch"] = {
    "Raum-Nr.": rooms,
    "Bezeichnung": [
        random.choice(["Pumpenraum", "Lager", "Schaltraum"]) for _ in rooms
    ],
    "Geschoss": [random.choice(["EG", "UG"]) for _ in rooms],
    "NGF": [round(random.uniform(8, 90), 1) for _ in rooms],
}
T["werkstoffe"] = {
    "Nr.": mats,
    "Kurzname": ["GX5CrNiMo19-11-2", "X5CrNi18-10", "S235JR", "GG25"],
    "Rm": ["440-640 MPa", "520-720 MPa", "360-510 MPa", "250 MPa"],
}
ROLE = [
    "identifier",
    "name",
    "measured_value",
    "category",
    "reference",
    "row_number",
    "note",
]
GOLD = {
    "pumpenliste": [
        "row_number",
        "identifier",
        "name",
        "measured_value",
        "measured_value",
        "reference",
        "reference",
        "reference",
        "note",
    ],
    "raumbuch": ["identifier", "name", "reference|category", "measured_value"],
    "werkstoffe": ["identifier", "name", "measured_value"],
}
UNIT = {
    ("pumpenliste", "Nenndruck [bar]"): "bar",
    ("pumpenliste", "Q max"): "m3/h",
    ("raumbuch", "NGF"): "m2",
    ("werkstoffe", "Rm"): "mpa",
}


def overlap(t: str, c: str) -> list[str]:
    v = {str(x) for x in T[t][c]}
    best = []
    for t2, columns in T.items():
        for c2, w in columns.items():
            if t2 == t:
                continue
            ws = {str(x) for x in w}
            if len(ws) == len(w) and v and len(v & ws) / len(v) > 0.9 and len(v) > 2:
                best.append(f"{t2}.{c2}")
    return best


def profile(t: str) -> dict:
    out = []
    for c, v in T[t].items():
        s = [str(x) for x in v]
        out.append(
            {
                "column": c,
                "distinct_ratio": round(len(set(s)) / len(s), 3),
                "empty_ratio": round(s.count("") / len(s), 2),
                "samples": sorted(set(s))[:5],
                "values_found_in": overlap(t, c),
            }
        )
    return {"table": t, "rows": len(next(iter(T[t].values()))), "columns": out}


S = json.dumps(
    {
        "type": "object",
        "properties": {
            "row_is_a": {"type": "string"},
            "columns": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "column": {"type": "string"},
                        "role": {"type": "string", "enum": ROLE},
                        "unit": {"type": "string"},
                        "english_name": {"type": "string"},
                        "refers_to": {"type": "string"},
                    },
                    "required": ["column", "role", "unit", "english_name", "refers_to"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["row_is_a", "columns"],
        "additionalProperties": False,
    }
)
P = """You describe tables. You see a profile of each column, not the rows. For every column choose one role.
identifier: names each row uniquely. name: readable name of the row. measured_value: a number with a physical unit. category: one of a few fixed values.
reference: the value is the key of a different thing, such as a room, material or drawing. row_number: only counts rows. note: free remarks.
row_is_a: English singular noun for what one row describes. unit: SI or common unit, empty if none. refers_to: English singular noun for the thing a reference points to, empty otherwise."""


def call(a: tuple[str, int]) -> tuple:
    t, r = a
    d = json.loads(
        subprocess.run(
            [
                "claude",
                "-p",
                "--model",
                "claude-haiku-5-5",
                "--system-prompt",
                P,
                "--json-schema",
                S,
                "--output-format",
                "json",
                "--tools",
                "",
                "--setting-sources",
                "",
                "--strict-mcp-config",
                "--no-session-persistence",
            ],
            input=json.dumps(profile(t), ensure_ascii=False),
            capture_output=True,
            text=True,
            timeout=80,
            check=False,
        ).stdout
    )
    return (
        t,
        r,
        d.get("structured_output"),
        d.get("total_cost_usd", 0),
        len(json.dumps(profile(t))),
    )


t0 = time.time()
with ThreadPoolExecutor(6) as ex:
    R = list(ex.map(call, [(t, r) for t in T for r in range(3)]))
hit = tot = uh = ut = 0
for t, r, o, _, n in R:
    g = GOLD[t]
    for col, want in zip(o["columns"], g, strict=False):
        tot += 1
        good = col["role"] in want.split("|")
        hit += good
        if not good:
            print("  miss", t, r, col["column"], col["role"], "wanted", want)
        k = (t, col["column"])
        if k in UNIT:
            ut += 1
            u = col["unit"].lower().replace("³", "3").replace("²", "2").replace("^", "")
            uh += u == UNIT[k]
    print(
        t,
        "run",
        r,
        "row_is_a=",
        o["row_is_a"],
        "| refs:",
        {x["column"]: x["refers_to"] for x in o["columns"] if x["role"] == "reference"},
        "| prompt chars",
        n,
    )
print(
    f"roles {hit}/{tot} units {uh}/{ut} cost {sum(x[3] for x in R):.4f} secs {time.time() - t0:.0f}"
)
