"""Step 2. The small model names candidate things, relations and attributes in each evidence record."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

from llm import TEXT, ask_all, many, obj, one_of
from project import fill, settings, spoken

PROSE = """You help to design a knowledge graph for {documents}. The text is {language}.
List the things in the text that help to answer questions like the ones below, and the relations between them.
- name: the shortest exact name from the text.
- kind: a short general English term, singular, for what this thing is, e.g. cable, software, norm. Never a brand or product name.
- quote: a short passage copied exactly from the text that shows the thing or the relation.
- relation: a verb phrase in UPPER_SNAKE_CASE. Source and target must be names from your list.
- A measured value such as {value} is not a thing.
- Skip page numbers, headings and addresses. At most 12 things. Return empty lists if nothing fits.

Questions:
"""
TABLE = """You help to design a knowledge graph for {documents}. You see the section, the caption and the first rows of one table. Cells are separated by |.
layout: rows_are_things (each row is a different thing, the first row is a header), name_value_sheet (each row is one property of the same thing), columns_are_things, or other.
kind: a short general English term, singular, for the thing that a row, a column or the whole sheet describes. Never a brand or product name.
fields: the columns if rows are things, otherwise the most useful properties, at most 15.
- label: the exact text from the table. If a table has several languages, use the {language} text.
- name: English, snake_case.
- role: identifier, name, measured_value, category, text, reference (the value names another thing such as a norm, a product or a part), or ignore.
- unit: the physical unit, or empty.
- target_kind: for a reference, a short general English term for the other thing, otherwise empty.
"""
THING = obj(name=TEXT, kind=TEXT, quote=TEXT)
LINK = obj(source=TEXT, relation=TEXT, target=TEXT, quote=TEXT)
FIELD = obj(
    label=TEXT,
    name=TEXT,
    role=one_of(
        "identifier",
        "name",
        "measured_value",
        "category",
        "text",
        "reference",
        "ignore",
    ),
    unit=TEXT,
    target_kind=TEXT,
)
PROSE_SCHEMA = obj(things=many(THING), relations=many(LINK))
TABLE_SCHEMA = obj(
    layout=one_of("rows_are_things", "name_value_sheet", "columns_are_things", "other"),
    kind=TEXT,
    fields=many(FIELD),
)
flat = lambda s: re.sub(r"[\s\u2010\u00ad-]+", "", s).lower()  # noqa: E731


def held_out(e: dict) -> bool:
    """Every fifth record is kept away from proposing. It is only used in the test."""
    return int(e["id"][-6:], 16) % 5 == 0


if __name__ == "__main__":
    run = Path(sys.argv[1])
    project = settings(run)
    records = [json.loads(x) for x in (run / "evidence.jsonl").read_text().splitlines()]
    records = [e for e in records if e["use"] and not held_out(e)]
    if (
        len(sys.argv) > 2 and len(records) > int(sys.argv[2])
    ):  # a large set: take the same share of every chapter, chosen by the hash of the record
        share = int(sys.argv[2]) / len(records)
        groups: dict[tuple, list[dict]] = {}
        for e in sorted(records, key=lambda e: e["id"][-6:]):
            groups.setdefault(
                (e["document"], e["section"].split(" > ")[0], e["kind"]), []
            ).append(e)
        records = [e for g in groups.values() for e in g[: math.ceil(len(g) * share)]]
    questions = "\n".join("- " + q["text"] for q in project["questions"])
    jobs = []
    for e in records:
        said = {"language": spoken(e, project)}
        head = f"Abschnitt: {e['section']}\n"
        if e["kind"] == "table":
            rows = "\n".join(" | ".join(r) for r in e["rows"][:14])
            jobs.append(
                (
                    fill(TABLE, project, **said),
                    TABLE_SCHEMA,
                    f"{head}Tabelle: {e['caption']}\n{rows[:3500]}",
                )
            )
        else:
            jobs.append(
                (
                    fill(PROSE, project, **said) + questions,
                    PROSE_SCHEMA,
                    head + e["text"],
                )
            )
    answers = ask_all(jobs)
    kept = dropped = 0
    out = []
    for e, a in zip(records, answers, strict=False):
        if not a:
            continue
        if e["kind"] != "table":  # code removes everything without an exact quote
            whole = flat(e["section"] + e["text"])
            for part in ("things", "relations"):
                good = [
                    x for x in a[part] if flat(x["quote"]) and flat(x["quote"]) in whole
                ]
                kept, dropped = kept + len(good), dropped + len(a[part]) - len(good)
                a[part] = good
        out.append(
            {
                "evidence": e["id"],
                "document": e["document"],
                "page": e["page"],
                "record": e["kind"],
                **a,
            }
        )
    (run / "candidates.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in out)
    )
    print(
        f"records {len(records)}, answered {len(out)}, items with exact quote {kept}, dropped {dropped}"
    )
