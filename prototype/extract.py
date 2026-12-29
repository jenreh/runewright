"""Step 4. The small model extracts things with the ontology. Tables are mapped once per table and read by code."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Collection
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "probes"))
from compile_ontology import OntologyFile, load
from consolidate import norm
from llm import SPENT, TEXT, ask_all, ask_every, many, obj, one_of
from project import fill, read, settings, spoken
from propose import flat, held_out

SUBJECT = """You see the repeated page headers and footers and the beginning of a {document}. Answer with the {subject} that the {short} describes.
name: the shortest exact {subject} name. aliases: other names, abbreviations and general words that this {short} uses for the same {subject}, e.g. '{alias}'."""
PROSE = """Extract things and relations from a passage of a {language} {document} for a knowledge graph.
{card}

Rules:
- name: the shortest exact name from the passage, without article. quote: a short passage copied exactly from the text.
- value: the value with its unit if the thing is {values}, otherwise empty.
- The {short} describes the {subject} "{name}". If the passage says {aliases}, use the name "{name}".
- Take only things that are named in the passage. Source and target must be names from your list or "{name}".
- Return empty lists if nothing fits."""
TABLE = """You map one table of a {document} to a knowledge graph. Code will read the rows with your mapping, so you do not copy any rows.
{card}

The {short} describes the {subject} "{name}".
- layout: rows_are_things (each row is a thing, the first row is a header), property_sheet (each row is one property and its value for the same thing), columns_are_things (each column is a thing, each row a property), or skip if no type fits, e.g. for a table of contents.
- row_type: the type of the thing in each row, or of the property in a property_sheet. Use Mixed if the rows are things of different types.
- owner: the exact name of the thing that the whole table is about. Look at the section and the caption first, because they often name a part or another product, e.g. {part}. Use "{name}" only if they name nothing else.
- owner_type: the type of the owner.
- owner_relation: the relation between the owner and the things in the rows, or none.
- columns: one entry for each column from left to right. use: name (the name of the thing), key (its article number or other identifier), value (its value), an attribute of the row type, e.g. for a column with explanations, a type name if the cells name other things of this type, or ignore.
- relation: if use is a type name, the relation between the row and the thing in the cell, otherwise none."""
ROWS = """Choose the entity type for each numbered line from a table of a {document}. Use Group for a line that is only a heading for the lines below it.
{card}"""


MANY = """- This {short} describes many {subject}s. The line "Abschnitt" often names the ones that the passage is about. Use their names as they are written there or in the passage. If neither names one, use "{name}"."""
COLUMNS = """In this table of a {document} each column is one thing, e.g. one model. Each line below is a property of these things, or it names another thing that belongs to them.
{card}

- column_type: the type of the things in the header.
- lines: only the lines that name another thing with a type of its own, e.g. a matching device. Leave out lines with values. type: the type of that thing. relation: the relation between the thing in the column and that thing."""
MODEL = re.compile(r"(?=.*\d)(?=.*[A-Z]{2})[A-Z][A-Z0-9 _/().,+-]{2,40}")


def half(e: dict) -> str:
    """The first half may be used to improve the ontology. The final half is only measured."""
    return "improve" if int(e["id"][-7:-5], 16) % 2 else "final"


def table_schema(o: OntologyFile) -> dict:
    attrs = sorted(
        {a.name for t in o.usable() for a in t.attributes}
        - {"value"}
        - {t.key for t in o.usable()}
    )
    types, rels = [t.name for t in o.usable()], [r.name for r in o.relations] + ["none"]
    return obj(
        layout=one_of(
            "rows_are_things", "property_sheet", "columns_are_things", "skip"
        ),
        row_type=one_of(*types, "Mixed", "None"),
        owner=TEXT,
        owner_type=one_of(*types, "None"),
        owner_relation=one_of(*rels),
        columns=many(
            obj(
                use=one_of("name", "key", "value", "ignore", *attrs, *types),
                relation=one_of(*rels),
            )
        ),
    )


def model_header(rows: list[list[str]]) -> int | None:
    """The line whose cells are model names, e.g. SRK20ZS-WF, so each column of the table is a thing."""
    for i, r in enumerate(rows[:4]):
        cells = [" ".join(c.split()) for c in r[1:] if c]
        if len(set(cells)) > 1 and sum(
            bool(MODEL.fullmatch(c)) for c in cells
        ) >= 0.7 * len(cells):
            return i
    return None


def many_things(records: list[dict]) -> set[str]:
    """Documents that describe many models. Their tables have model names as columns."""
    seen = defaultdict(set)
    for e in records:
        if (
            e["kind"] == "table"
            and e["use"]
            and (h := model_header(e["rows"])) is not None
        ):
            seen[e["document"]] |= {c for c in e["rows"][h][1:] if c}
    return {d for d, names in seen.items() if len(names) > 5}


def turned(e: dict, several: Collection[str]) -> list[list[str]] | None:
    """The rows of a table with one model in each column, or None. A table with one model in each row is turned first. The first two cells of a row are the property and its unit."""
    if e["document"] not in several:
        return None
    rows = [r for r in e["rows"] if any(r)]
    if (h := model_header(rows)) is None:
        first = [r[0] for r in rows[1:]]
        if (
            len(first) < 3
            or len(rows[0]) < 4
            or sum(bool(MODEL.fullmatch(c)) for c in first) < 0.7 * len(first)
            or sum(
                bool(re.fullmatch(r"[\d.,x -]*", c)) for r in rows[1:] for c in r[1:]
            )
            < 0.6 * len(first) * (len(rows[0]) - 1)
        ):
            return None
        flat_ = [list(r) for r in zip(*rows, strict=False)]
        unit = next((r[1] for r in flat_[1:] if not r[0] and len(set(r[1:])) == 1), "")
        rows = [[flat_[0][0], "", *flat_[0][1:]]] + [
            [r[0], unit, *r[1:]] for r in flat_[1:] if r[0]
        ]
        again = [i for i, r in enumerate(rows) if r[0] == rows[0][0]]
        if (
            len(again) > 1
            and len(
                {b - a for a, b in zip(again, [*again[1:], len(rows)], strict=False)}
            )
            == 1
        ):  # two tables side by side with the same header
            size = again[1]
            rows = [
                [*rows[k][:2], *(c for i in again for c in rows[i + k][2:])]
                for k in range(size)
            ]
        return rows
    start = next(j for j, c in enumerate(rows[h]) if j and c)
    rows = [[r[0], " ".join(x for x in r[1:start] if x), *r[start:]] for r in rows[h:]]
    return rows


def only_numbers(e: dict, several: Collection[str]) -> bool:
    """A field of numbers, e.g. the capacity for every pair of temperatures. It stays a passage for the text search and is not read into the graph."""
    if (
        e["kind"] != "table"
        or e["document"] not in several
        or turned(e, several)
        or len(e["rows"][0]) < 5
        or len(e["rows"]) < 5
    ):
        return False
    cells = [c for r in e["rows"][1:] for c in r[1:] if c]
    return sum(bool(re.fullmatch(r"[-–]?[\d.,]+", c)) for c in cells) > 0.6 * len(cells)


def main_type(o: OntologyFile) -> str:
    """The type of the thing that one document describes."""
    return o.main_type()


def subjects(records: list[dict], project: dict) -> dict[str, dict]:
    docs = sorted({e["document"] for e in records})

    def text(d: str) -> str:
        notes_first = sorted(records, key=lambda e: e["kind"] != "note")
        return "\n".join(
            e["text"]
            for e in notes_first
            if e["document"] == d and (e["use"] or e["kind"] == "note")
        )[:3000]

    found = dict(
        zip(
            docs,
            ask_every(
                [
                    (
                        fill(SUBJECT, project),
                        obj(name=TEXT, aliases=many(TEXT)),
                        text(d),
                    )
                    for d in docs
                ]
            ),
            strict=False,
        )
    )
    for (
        d,
        s,
    ) in (
        found.items()
    ):  # the heading above most of the text is the title of the document
        first = Counter(
            e["section"].split(" > ")[0]
            for e in records
            if e["document"] == d and e["use"]
        )
        s["titles"] = [
            t for t, n in first.items() if t and n > 0.5 * sum(first.values())
        ]
    return found | {
        d: found[d] | v
        for d in docs
        for k, v in (project.get("subjects") or {}).items()
        if d.startswith(k)
    }  # corrections of the team


def jobs_for(
    o: OntologyFile,
    records: list[dict],
    subj: dict,
    run: int,
    project: dict,
    *,
    several: Collection[str] = frozenset(),
) -> list[tuple]:
    out = []
    one = next(line for line in PROSE.splitlines() if "describes the" in line)
    for e in records:
        s = subj[e["document"]]
        words = {
            "card": o.card(),
            "name": s["name"],
            "language": spoken(e, project),
            "aliases": " or ".join(f'"{a}"' for a in s["aliases"][:5])
            or f'"{project["profile"]["alias"]}"',
        }
        head = f"Abschnitt: {e['section']}\n"
        if e["kind"] == "table" and (rows := turned(e, several)):
            types, rels = [t.name for t in o.usable()], [r.name for r in o.relations]
            schema = obj(
                column_type=one_of(*types),
                lines=many(
                    obj(
                        line={"type": "integer"},
                        type=one_of(*types),
                        relation=one_of(*rels),
                    )
                ),
            )
            out.append(
                (
                    fill(COLUMNS, project, **words),
                    schema,
                    f"{head}Tabelle: {e['caption']}\nKopf: {' | '.join(rows[0])}\n"
                    + "\n".join(
                        f"{i} {' | '.join(r[:5])[:140]}"
                        for i, r in enumerate(rows)
                        if i
                    ),
                    run,
                )
            )
            continue
        if e["kind"] == "table":
            rows = "\n".join(" | ".join(r) for r in e["rows"][:9])
            out.append(
                (
                    fill(TABLE, project, **words),
                    table_schema(o),
                    f"{head}Tabelle: {e['caption']}\nSpalten: {len(e['rows'][0])}\n{rows[:3000]}",
                    run,
                )
            )
        else:
            out.append(
                (
                    fill(
                        PROSE.replace(one, MANY) if e["document"] in several else PROSE,
                        project,
                        **words,
                    ),
                    o.answer_schema(),
                    head + e["text"],
                    run,
                )
            )
    return out


def oriented(o: OntologyFile, a: str, rel: str, b: str) -> bool | None:
    """True if a -> b is allowed, False if only b -> a is allowed, None if neither."""
    pairs = next((r.pairs for r in o.relations if r.name == rel), [])
    return True if (a, b) in pairs else False if (b, a) in pairs else None


def nearest(row: list[str], j: int, start: int) -> str:
    """The cell itself, else the next filled cell to the left, else the next one to the right."""
    return (
        row[j]
        or next((row[k] for k in range(j - 1, start - 1, -1) if row[k]), "")
        or next((c for c in row[j:] if c), "")
    )


def spread(e: dict) -> list[list[str]]:
    """A table that the model reads as one thing for each column, without clear model names in the header. A merged cell counts for the columns next to it.
    If values stand under no header, their column is not certain. Then only a row with one value for all columns is used, because a missing value is better than a wrong one."""
    rows = [list(r) for r in e["rows"] if any(r)]
    start = next((j for j, c in enumerate(rows[0]) if j and c), 1)
    out, above = [], ""
    keep = [j for j in range(start, len(rows[0])) if rows[0][j]]
    unsure = any(
        c and j not in keep for r in rows[1:] for j, c in enumerate(r) if j >= start
    )
    for r in rows:
        above = r[0] or above
        label = " ".join(dict.fromkeys(x for x in (above, *r[1:start]) if x))
        if unsure and r is not rows[0] and sum(map(bool, r[start:])) != 1:
            continue
        out.append([label, "", *(nearest(r, j, start) for j in keep)])
    return out


def read_columns(
    o: OntologyFile, e: dict, rows: list[list[str]], m: dict | None
) -> dict:
    """Code reads a table with one model in each column. Every cell becomes a value with the name of its property and its model."""
    ents, rels, holder = (
        {},
        [],
        next(
            (
                t.name
                for t in o.usable()
                if any(a.name == "value" for a in t.attributes)
            ),
            None,
        ),
    )
    if not m or not holder:
        return {"entities": [], "relations": []}
    things = [" ".join(c.split()) for c in rows[0][2:]]
    named = {x["line"]: x for x in m["lines"]}
    fits = [
        r.name
        for r in o.relations
        if oriented(o, m["column_type"], r.name, holder) is not None
    ]
    label_count = Counter(r[0] for r in rows)
    group = ""

    def link(a: str, rel: str, b: str, tb: str, quote: str) -> None:
        way = oriented(o, m["column_type"], rel, tb)
        if way is not None:
            s, st, t, tt = (
                (a, m["column_type"], b, tb) if way else (b, tb, a, m["column_type"])
            )
            rels.append(
                {
                    "source": s,
                    "source_type": st,
                    "rel_type": rel,
                    "target": t,
                    "target_type": tt,
                    "quote": quote,
                }
            )

    for t in things:
        if t:
            ents[(norm(t), m["column_type"])] = {
                "name": t,
                "type": m["column_type"],
                "value": "",
                "quote": e["caption"],
            }
    for i, r in enumerate(rows[1:], 1):
        cells = r[2:]
        if not any(cells) and not r[1]:
            group = r[0]
            continue
        if not any(cells):  # one value for all models stands in the column of the unit
            r, cells = [r[0], ""], [r[1]] * len(things)
        elif len([c for c in cells if c]) == 1 and len(things) > 1:
            cells = [next(c for c in cells if c)] * len(things)
        label = " ".join(
            (
                f"{group} {r[0]}"
                if label_count[r[0]] > 1 or not re.search(r"[^\W\d_]{3}", r[0])
                else r[0]
            ).split()
        )
        for thing, c in zip(things, cells, strict=False):
            c = " ".join(c.split())
            if not thing or not label or c in ("", "-", "–"):
                continue
            quote = " | ".join(
                x for x in (e["section"].split(" > ")[-1], group, r[0], r[1], c) if x
            )
            if i in named and MODEL.fullmatch(c):
                ents.setdefault(
                    (norm(c), named[i]["type"]),
                    {"name": c, "type": named[i]["type"], "value": "", "quote": quote},
                )
                link(thing, named[i]["relation"], c, named[i]["type"], quote)
            else:
                name = f"{label} {thing}"[:120]
                ents.setdefault(
                    (norm(name), holder),
                    {
                        "name": name,
                        "type": holder,
                        "value": f"{c} {r[1]}".strip(),
                        "quote": quote,
                    },
                )
                if fits:
                    link(thing, fits[0], name, holder, quote)
    return {"entities": list(ents.values()), "relations": rels}


class Found:
    """The things and relations that code has read from one table."""

    def __init__(self, o: OntologyFile) -> None:
        self.o = o
        self.ents: dict[tuple, dict] = {}
        self.rels: list[dict] = []

    def thing(self, name: str, typ: str, quote: str, **more) -> str:
        name = re.sub(r"\s*\d\)\s*$", "", " ".join(name.split()))[:120]
        if name:
            self.ents.setdefault(
                (norm(name), typ),
                {"name": name, "type": typ, "value": "", "quote": quote} | more,
            )
        return name

    def link(
        self, a: tuple[str, str], rel: str, b: tuple[str, str], quote: str
    ) -> None:
        """Both ends are pairs of name and type. The relation is turned if only the other direction is allowed."""
        way = oriented(self.o, a[1], rel, b[1])
        if a[0] and b[0] and way is not None:
            (s, st), (t, tt) = (a, b) if way else (b, a)
            self.rels.append(
                {
                    "source": s,
                    "source_type": st,
                    "rel_type": rel,
                    "target": t,
                    "target_type": tt,
                    "quote": quote,
                }
            )


def cell(row: list[str], use: list[str], kind: str) -> str:
    """The text of all cells of a row that are used for the same thing, e.g. the name."""
    return " ".join(
        row[j] for j in range(len(row)) if use[j] == kind and row[j]
    ).strip()


def arranged(
    o: OntologyFile, e: dict, m: dict
) -> tuple[list[list[str]], list[str], int, dict]:
    """The rows, the use of each column, the column with the name, and the mapping, after the exceptions of each layout."""
    rows = e["rows"]
    use = [c["use"] for c in m["columns"]] + ["ignore"] * len(rows[0])
    if m["layout"] == "columns_are_things":
        rows, use = (
            [list(r) for r in zip(*rows, strict=False)],
            ["name"] + ["ignore"] * len(rows),
        )
    if m["layout"] == "property_sheet" and "name" not in use[: len(rows[0])]:
        use = ["name", "value", *use[2:]]
    width = len(rows[0])
    if (
        m["layout"] == "property_sheet" and m["row_type"] == "Mixed"
    ):  # every row of a property sheet is a property
        m = m | {
            "row_type": next(
                (
                    t.name
                    for t in o.usable()
                    if any(a.name == "value" for a in t.attributes)
                ),
                "Mixed",
            )
        }
    if (
        "name" not in use[:width]
    ):  # a thing needs a name: take the identifier, else the first column that is used
        use[
            use.index("key")
            if "key" in use[:width]
            else next((j for j in range(width) if use[j] != "ignore"), 0)
        ] = "name"
    first, joined = use.index("name"), []
    for r in map(
        list, rows
    ):  # a name that is split over several rows, e.g. "Sicher‐" and "heitssystem"
        if (
            joined
            and joined[-1][first].endswith("\u2010")
            and r[first]
            and not any(c for j, c in enumerate(r) if j != first)
        ):
            joined[-1][first] = joined[-1][first][:-1] + r[first]
        else:
            joined.append(r)
    rows = joined
    if (
        m["layout"] == "rows_are_things"
        and width == 2
        and "value" in use[:2]
        and re.search(r"\d", rows[0][use.index("value")])
    ):
        m = m | {
            "layout": "property_sheet"
        }  # the first row already holds a value, so the table has no header
    for i in range(
        1, len(rows)
    ):  # merged cells: an empty name belongs to the thing above
        if not rows[i][first] and any(rows[i]):
            rows[i][first] = rows[i - 1][first]
    return rows, use, first, m


def read_fixed_names(
    o: OntologyFile,
    found: Found,
    rows: list[list[str]],
    made: dict[int, tuple[str, str]],
    whole: tuple[str, str],
) -> None:
    """Code finds names with a fixed form, e.g. norm numbers inside a value. They belong to the value in this row, else to the whole table."""
    for t in o.usable():
        if not t.pattern:
            continue
        for i, r in enumerate(rows):
            quote = " | ".join(x for x in r if x)
            bearer = made[i] if i in made and allowed(o, made[i][1], t.name) else whole
            fits = allowed(o, bearer[1], t.name)
            if len(fits) != 1:
                continue
            hits = {re.sub(r"\s+", " ", h) for h in re.findall(t.pattern, " ".join(r))}
            for hit in sorted(hits):
                found.thing(hit, t.name, quote)
                found.link(bearer, fits[0], (hit, t.name), quote)


def allowed(o: OntologyFile, source: str, target: str) -> list[str]:
    return [r.name for r in o.relations if (source, target) in r.pairs]


def read_tables(
    o: OntologyFile,
    records: list[dict],
    maps: list[dict | None],
    run: int,
    project: dict,
) -> dict[str, dict]:
    """Code reads every row with the mapping. Only tables with mixed rows need one more question."""
    mixed = [
        (e, m)
        for e, m in zip(records, maps, strict=False)
        if m and m["row_type"] == "Mixed" and m["layout"] == "rows_are_things"
    ]
    types = [t.name for t in o.usable()] + ["Group", "Other"]
    holder = next(
        (t.name for t in o.usable() if any(a.name == "value" for a in t.attributes)),
        None,
    )
    asked = (
        ask_all(
            [
                (
                    fill(ROWS, project, card=o.card()),
                    obj(types=many(obj(line={"type": "integer"}, type=one_of(*types)))),
                    "\n".join(
                        f"{i} {' | '.join(r)[:160]}"
                        for i, r in enumerate(e["rows"])
                        if i
                    ),
                    run,
                )
                for e, _ in mixed
            ]
        )
        if mixed
        else []
    )
    rowtype = {
        e["id"]: {x["line"]: x["type"] for x in (a or {"types": []})["types"]}
        for (e, _), a in zip(mixed, asked, strict=False)
    }
    result = {}
    for e, m in zip(records, maps, strict=False):
        found = Found(o)
        if m and m["layout"] != "skip" and m["row_type"] != "None":
            rows, use, first, m = arranged(o, e, m)
            width = len(rows[0])
            body = [
                r[first] for r in rows[0 if m["layout"] == "property_sheet" else 1 :]
            ]
            second = next(
                (
                    j
                    for j in range(width)
                    if j != first and use[j] != "ignore" and use[j] not in types
                ),
                None,
            )
            twice = (
                {n for n in body if body.count(n) > 1} if second is not None else set()
            )
            if owner := (m["owner"] if m["owner_type"] != "None" else ""):
                found.thing(owner, m["owner_type"], e["caption"])
            many_values = use[: len(rows[0])].count("value") > 1 or any(
                re.match(r"(?i)min|typ|max", h) for h in rows[0][1:]
            )
            if (
                many_values and m["layout"] != "columns_are_things"
            ):  # keep the header, e.g. Minimal 16 V, Maximal 30 V
                use = [
                    "value"
                    if u in ("value", "ignore", "condition")
                    and re.match(r"(?i)min|typ|max", h)
                    else u
                    for u, h in zip(use, rows[0], strict=False)
                ]
            made: dict[int, tuple[str, str]] = {}
            for i, r in enumerate(rows):
                if (i == 0 and m["layout"] != "property_sheet") or (
                    len(set(r)) == 1 and len(r) > 1
                ):
                    continue
                typ = rowtype.get(e["id"], {}).get(i, m["row_type"])
                name = cell(r, use, "name") or cell(r, use, "key")
                quote = " | ".join(x for x in r if x)
                if typ in ("Group", "Other", "Mixed") or not name:
                    continue
                value = "; ".join(
                    f"{rows[0][j]} {r[j]}" if many_values and i else r[j]
                    for j in range(len(r))
                    if use[j] == "value" and r[j] not in ("", "-", "–")
                )
                if not re.search(
                    r"[^\W\d_]", name
                ):  # a dash is no name, and a bare number needs its column header
                    if not re.search(r"\d", name) or not i or not rows[0][first]:
                        continue
                    name = f"{rows[0][first]} {name}"
                if (
                    second is not None and r[first] in twice and r[second]
                ):  # the name alone is not unique, e.g. one LED with several states
                    name = f"{name}: {r[second]}"
                name = found.thing(
                    name,
                    typ,
                    quote,
                    value=value,
                    key=cell(r, use, "key"),
                    attributes={
                        u: re.sub(r"^[xX●•✓✔]$", "yes", cell(r, use, u))
                        for u in sorted(
                            {*use[:width]} - {"name", "key", "value", "ignore", *types}
                        )
                        if cell(r, use, u)
                    },
                )
                made[i] = (name, typ)
                fits = [
                    r_.name
                    for r_ in o.relations
                    if oriented(o, m["owner_type"], r_.name, typ) is not None
                ]
                if (
                    owner
                    and (
                        m["owner_relation"] in fits
                        or (len(fits) == 1 and m["owner_relation"] != "none")
                    )
                ):  # a wrong relation is replaced by the only allowed one, "none" stays none
                    found.link(
                        (owner, m["owner_type"]),
                        m["owner_relation"] if m["owner_relation"] in fits else fits[0],
                        (name, typ),
                        quote,
                    )
                for j, c in enumerate(m["columns"][: len(r)]):
                    if c["use"] in types and r[j] and r[j] not in ("-", "–"):
                        head = (
                            rows[0][j][:80] if i and c["use"] == holder else ""
                        )  # an amount needs its column header, else nobody knows what it stands for
                        part = (
                            found.thing(f"{head}: {r[j]}", c["use"], quote, value=r[j])
                            if head
                            else found.thing(r[j], c["use"], quote)
                        )
                        found.link((name, typ), c["relation"], (part, c["use"]), quote)
            if owner:
                read_fixed_names(o, found, rows, made, (owner, m["owner_type"]))
        result[e["id"]] = {
            "entities": list(found.ents.values()),
            "relations": found.rels,
        }
    return result


def vote(maps: list[dict | None]) -> dict | None:
    """The mapping that most calls agree on. A mapping that reads the table wins against skip if there is a tie."""
    if any(
        m and "layout" not in m for m in maps
    ):  # a table with one model in each column
        maps = [m for m in maps if m]
        return max(maps, key=lambda m: sum(m == x for x in maps))

    def key(m: dict) -> str:
        return json.dumps(
            [
                m["layout"],
                m["row_type"],
                [c["use"] for c in m["columns"]],
            ]
        )

    read_well = [m for m in maps if m]
    count = Counter(key(m) for m in read_well)
    return (
        max(read_well, key=lambda m: (count[key(m)], m["layout"] != "skip"))
        if read_well
        else None
    )


def extract(
    o: OntologyFile, records: list[dict], subj: dict, project: dict, run: int = 0
) -> list[dict]:
    here = {e["id"] for e in records}
    several = many_things(records) | set(project.get("several") or [])
    own = [
        e
        for e in records
        if e.get("continues") not in here
        or (e["kind"] == "table" and turned(e, several))
    ]  # a continued table uses the mapping of its first part
    fields = {e["id"] for e in records if only_numbers(e, several)}
    calls = [
        (e, r)
        for e in own
        if e["id"] not in fields
        for r in (range(run * 3, run * 3 + 3) if e["kind"] == "table" else [run])
    ]
    got = defaultdict(list)
    for (e, _), a in zip(
        calls,
        ask_all(
            [jobs_for(o, [e], subj, r, project, several=several)[0] for e, r in calls],
            24,
        ),
        strict=False,
    ):
        got[e["id"]].append(a)
    got |= {
        k: [
            {
                "layout": "skip",
                "row_type": "None",
                "owner": "",
                "owner_type": "None",
                "owner_relation": "none",
                "columns": [],
            }
        ]
        for k in fields
    }
    answers = [
        vote(
            got[
                e.get("continues")
                if e.get("continues") in here and e["id"] not in got
                else e["id"]
            ]
        )
        if e["kind"] == "table"
        else got[e["id"]][0]
        for e in records
    ]
    wide = {
        e["id"]: (rows, a)
        for e, a in zip(records, answers, strict=False)
        if e["kind"] == "table" and (rows := turned(e, several))
    }
    for e, a in zip(records, answers, strict=False):
        if (
            e["kind"] == "table"
            and e["document"] in several
            and a
            and a.get("layout") == "columns_are_things"
            and a["row_type"] not in ("Mixed", "None")
        ):
            wide[e["id"]] = (spread(e), {"column_type": a["row_type"], "lines": []})
    tabs = [
        (e, a)
        for e, a in zip(records, answers, strict=False)
        if e["kind"] == "table" and e["id"] not in wide
    ]
    tables = {
        e["id"]: read_columns(o, e, *wide[e["id"]]) for e in records if e["id"] in wide
    } | read_tables(o, [e for e, _ in tabs], [a for _, a in tabs], run, project)
    out = []
    for e, a in zip(records, answers, strict=False):
        if e["kind"] == "table":
            r = tables[e["id"]] | {"map": a, "dropped": 0, "wrong_pairs": 0}
        elif not a:
            r = {
                "entities": [],
                "relations": [],
                "dropped": 0,
                "wrong_pairs": 0,
                "failed": True,
            }
        else:
            whole = flat(e["section"] + e["text"])
            ents = [
                x
                for x in a["entities"]
                if flat(x["quote"]) and flat(x["quote"]) in whole
            ]
            rels = [
                x
                for x in a["relations"]
                if flat(x["quote"]) and flat(x["quote"]) in whole
            ]
            typ = {norm(x["name"]): x["type"] for x in ents}
            typ.setdefault(norm(subj[e["document"]]["name"]), main_type(o))
            good, refused = [], []
            for x in rels:
                ta, tb = typ.get(norm(x["source"])), typ.get(norm(x["target"]))
                way = oriented(o, ta, x["rel_type"], tb) if ta and tb else None
                if way is not None:
                    s, t = (
                        (x["source"], x["target"])
                        if way
                        else (x["target"], x["source"])
                    )
                    good.append(
                        {
                            "source": s,
                            "source_type": ta if way else tb,
                            "rel_type": x["rel_type"],
                            "target": t,
                            "target_type": tb if way else ta,
                            "quote": x["quote"],
                            "turned": not way,
                        }
                    )
                elif (
                    ta and tb and "Other" not in (ta, tb)
                ):  # the gap check looks at these
                    refused.append(
                        {
                            "source": x["source"],
                            "source_type": ta,
                            "rel_type": x["rel_type"],
                            "target": x["target"],
                            "target_type": tb,
                            "quote": x["quote"],
                        }
                    )
            r = {
                "entities": ents,
                "relations": good,
                "dropped": len(a["entities"])
                + len(a["relations"])
                - len(ents)
                - len(rels),
                "wrong_pairs": len(rels) - len(good),
                "refused": refused,
            }
        out.append(
            {
                "evidence": e["id"],
                "document": e["document"],
                "page": e["page"],
                "record": e["kind"],
                "run": run,
                **r,
            }
        )
    return out


if __name__ == "__main__":
    folder, onto, part, runs = (
        Path(sys.argv[1]),
        load(sys.argv[2]),
        sys.argv[3],
        int(sys.argv[4]),
    )
    records = [
        json.loads(x) for x in (folder / "evidence.jsonl").read_text().splitlines()
    ]
    project = settings(folder)
    subj = subjects(records, project)
    (folder / "subjects.json").write_text(
        json.dumps(subj, ensure_ascii=False, indent=1)
    )
    print({d: (s["name"], s["aliases"][:4]) for d, s in subj.items()})
    marks = (read(folder, "marked.yaml") or {}).get(part, {})
    chosen = [
        e
        for e in records
        if e["use"]
        and (
            e["id"][-6:] in marks or part == "all" or (held_out(e) and half(e) == part)
        )
    ]
    results = [x for r in range(runs) for x in extract(onto, chosen, subj, project, r)]
    (folder / f"extracted-{part}.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in results)
    )
    print("records", len(chosen), "runs", runs, SPENT)
