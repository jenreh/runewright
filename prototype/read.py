"""Step 1. Turn PDF files into evidence records: prose, tables and figure legends, in the project language only."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise
from pathlib import Path
from typing import Any

import pymupdf

STOP = {
    "de": [
        "der",
        "die",
        "das",
        "und",
        "ist",
        "nicht",
        "mit",
        "für",
        "den",
        "von",
        "zu",
        "auf",
        "bei",
        "wird",
        "werden",
        "eine",
        "ein",
        "im",
        "des",
        "dem",
        "oder",
        "sind",
        "durch",
        "nach",
    ],
    "en": [
        "the",
        "and",
        "is",
        "not",
        "with",
        "for",
        "of",
        "to",
        "on",
        "at",
        "be",
        "are",
        "by",
        "or",
        "this",
        "that",
        "from",
        "when",
        "can",
        "has",
        "if",
        "in",
    ],
    "fr": [
        "le",
        "la",
        "les",
        "et",
        "est",
        "pas",
        "avec",
        "pour",
        "des",
        "du",
        "une",
        "un",
        "sur",
        "par",
        "dans",
        "ou",
        "être",
        "en",
        "au",
    ],
    "es": [
        "el",
        "la",
        "los",
        "y",
        "es",
        "no",
        "con",
        "para",
        "del",
        "una",
        "un",
        "por",
        "en",
        "se",
        "las",
        "al",
        "o",
        "que",
    ],
    "it": [
        "il",
        "la",
        "gli",
        "e",
        "è",
        "non",
        "con",
        "per",
        "del",
        "una",
        "un",
        "di",
        "in",
        "si",
        "dei",
        "al",
        "o",
        "che",
        "della",
    ],
    "pt": [
        "o",
        "a",
        "os",
        "e",
        "é",
        "não",
        "com",
        "para",
        "do",
        "uma",
        "um",
        "por",
        "em",
        "se",
        "das",
        "ao",
        "ou",
        "que",
        "da",
    ],
    "nl": [
        "de",
        "het",
        "en",
        "is",
        "niet",
        "met",
        "voor",
        "van",
        "een",
        "op",
        "bij",
        "wordt",
        "worden",
        "te",
        "door",
        "of",
        "zijn",
        "in",
    ],
    "da": [
        "og",
        "er",
        "ikke",
        "med",
        "for",
        "af",
        "en",
        "et",
        "på",
        "ved",
        "bliver",
        "til",
        "den",
        "det",
        "der",
        "eller",
        "skal",
    ],
}
MAX = 1200


def language(text: str, home: str = "de") -> str:
    """Most frequent stop words win. Text counts as foreign only if the evidence is clear."""
    words = re.findall(r"[a-zäöüßéèàçøåæñãõ]+", text.lower())
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
        return "ja"
    score = {k: sum(w in v for w in words) for k, v in STOP.items()}
    best = max(score, key=score.__getitem__)
    if best == home or (score[home] >= 3 and score[home] * 2 > score[best]):
        return home if score[home] >= 2 else "?"
    return best if score[best] >= 4 and score[best] > 2 * score[home] else "?"


def join_lines(text: str) -> str:
    text = re.sub(r"[\u2010\u00ad-]\n(?=[a-zäöüß])", "", text)
    text = re.sub(r"[ \t\u00a0]*\n[ \t]*", "\n", text).strip()
    return re.sub(r"(?m)^[O•►]\s+", "- ", text)  # bullet signs of these manuals


def upright(page: pymupdf.Page) -> pymupdf.Page:
    """A page whose text mostly runs up or down, e.g. a drawing in landscape format, is turned so that the text is horizontal."""
    turn = Counter()
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            turn[tuple(round(v) for v in line["dir"])] += sum(
                len(s["text"].strip()) for s in line["spans"]
            )
    way = max(turn, key=turn.__getitem__) if turn else (1, 0)
    if (
        way not in ((0, -1), (0, 1)) or page.rotation
    ):  # a page with a rotation mark is already shown upright
        return page
    new = pymupdf.open().new_page(width=page.rect.height, height=page.rect.width)
    new.show_pdf_page(
        new.rect, page.parent, page.number, rotate=-90 if way == (0, -1) else 90
    )
    return new


def words_of(page: pymupdf.Page, box: pymupdf.Rect) -> list[tuple]:
    """Words with their middle. Text that is printed twice for a bold look counts once."""
    out = []
    for x0, y0, x1, y1, w, *_ in sorted(
        page.get_text("words", clip=box), key=lambda w: (w[1], w[0])
    ):
        if not any(
            w == o[4] and abs(x0 - o[0]) < 2 and abs(y0 - o[1]) < 2 for o in out[-40:]
        ):
            out.append((x0, y0, x1, y1, w))
    return out


def lines_of(words: list[tuple]) -> list[list[tuple]]:
    """Words on the same height form a line."""
    lines: list[list[tuple]] = []
    for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
        mid = (w[1] + w[3]) / 2
        if lines and mid - sum((o[1] + o[3]) / 2 for o in lines[-1]) / len(
            lines[-1]
        ) < 0.45 * (w[3] - w[1]):
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(x) for x in lines]


def broken(rows: list[list[str]]) -> bool:
    """The search for tables cut the text at the wrong places: the names of the rows stand alone, or letters are doubled."""
    alone = sum(
        (bool(a[0]) and not any(a[1:]) and not b[0] and any(b[1:]))
        or (not a[0] and any(a[1:]) and bool(b[0]) and not any(b[1:]))
        for a, b in pairwise(rows)
    )
    doubled = sum(
        bool(re.search(r"([A-Za-z])\1([A-Za-z])\2([A-Za-z])\3", c))
        for r in rows
        for c in r
    )
    head = max(rows[:3], key=lambda r: sum(bool(c) for c in r))[1:]
    models = sum(
        bool(re.fullmatch(r"(?=\S*\d)[A-Z]{2,}\S*", c)) for c in head
    )  # the columns are devices, so every row is one line
    return (
        alone > 0.25 * len(rows)
        or doubled > 3
        or (models > 2 and models >= 0.6 * sum(bool(c) for c in head))
    )


def rebuilt(page: pymupdf.Page, table: Any) -> list[list[str]]:
    """Read the table again from the positions of the words. The columns come from the line with the most separate cells."""
    # The rectangle grows, so this is no list that could be joined.
    box = pymupdf.Rect(table.bbox) + (-2, -9, 2, 2)  # noqa: RUF005
    lines = lines_of(words_of(page, box))

    def cells(line: list[tuple]) -> list[tuple]:  # noqa: E306
        out: list[list] = []
        for x0, y0, x1, y1, w in line:
            if out and x0 - out[-1][1] < 0.9 * (y1 - y0):
                out[-1][1], out[-1][2] = x1, out[-1][2] + " " + w
            else:
                out.append([x0, x1, w])
        return [tuple(c) for c in out]

    split = [cells(x) for x in lines]
    wide = Counter(len(c) for c in split if len(c) > 2)
    if not wide:
        return []
    n = max(wide, key=lambda k: (wide[k] > 1, k))
    model = [c for c in split if len(c) == n]
    mids = [
        sorted((c[j][0] + c[j][1]) / 2 for c in model)[len(model) // 2]
        for j in range(n)
    ]
    left = min(c[0][0] for c in split if c)
    rows = []
    for line in split:
        row = [""] * n
        for x0, x1, w in line:
            j = (
                0
                if x0 < left + 4
                else min(range(n), key=lambda j: abs(mids[j] - (x0 + x1) / 2))
            )
            row[j] = (row[j] + " " + w).strip()
        rows.append(row)
    return rows


def dots(page: pymupdf.Page, drawings: list[dict]) -> list[dict]:
    """A table that only has dots, e.g. which indoor unit fits which outdoor unit. Every dot becomes a row with the names of its line and its column."""
    small = [
        d["rect"]
        for d in drawings
        if d.get("fill")
        and 3 < d["rect"].width < 12
        and abs(d["rect"].width - d["rect"].height) < 1.5
    ]
    spots = sorted(
        {(round((r.x0 + r.x1) / 2), round((r.y0 + r.y1) / 2)) for r in small},
        key=lambda s: (s[1], s[0]),
    )
    often = Counter(x for x, _ in spots)
    spots = [
        s for s in spots if often[s[0]] > 1
    ]  # a dot that stands alone in its column is something else
    across, down = Counter(x for x, _ in spots), Counter(y for _, y in spots)
    if len(spots) < 12 or len(across) < 3 or len(down) < 4 or len(across) > 40:
        return []
    top, first = min(down), min(across)
    lines = lines_of(words_of(page, page.rect))
    text = lambda ws: " ".join(w[4] for w in ws)  # noqa: E731
    heads = [
        ln
        for ln in lines
        if -40 < ln[0][1] - top < 0
        and sum(any(w[0] - 3 < x < w[2] + 3 for w in ln) for x in across)
        >= 0.7 * len(across)
    ]
    if not heads:
        return []
    head = heads[-1]
    corner = text([w for w in head if w[2] < first - 6]) or "Spalte"
    names = {
        y: text([w for w in ln if w[2] < first - 4])
        for y in down
        for ln in lines
        if abs((ln[0][1] + ln[0][3]) / 2 - y) < 4
    }
    label = [
        text([w for w in ln if w[2] < first - 4])
        for ln in lines
        if head[0][3] - 4 <= ln[0][1] < top - 6
    ]
    rows = [[(label or ["Zeile"])[-1] or "Zeile", corner]]
    for x, y in spots:
        col = [w[4] for w in head if w[0] - 3 < x < w[2] + 3]
        if names.get(y) and col:
            rows.append([names[y], col[0]])
    return (
        [
            {
                "bbox": [
                    round(first) - 60,
                    round(head[0][1]),
                    round(max(across)) + 10,
                    round(max(down)) + 8,
                ],
                "rows": rows,
            }
        ]
        if len(rows) > 12
        else []
    )


def cells_of(rows: list[list[str | None]]) -> list[list[str]]:
    """A cell that is merged over several model columns counts for each of them. PyMuPDF gives None for the covered cells."""
    models = max(
        (
            sum(
                bool(re.fullmatch(r"\d{3,4}|(?=\S*\d)[A-Z]{2,}\S*", c or "")) for c in r
            )
            for r in rows[:4]
        ),
        default=0,
    )
    out = []
    for r in rows:
        r = list(r)
        for j in range(3, len(r)):
            if models > 2 and r[j] is None and r[j - 1]:
                r[j] = r[j - 1]
        out.append([(c or "").strip() for c in r])
    return out


def page_parts(job: tuple[str, int]) -> dict:
    path, n = job
    page = upright(pymupdf.open(path)[n])
    lines, area = page.get_drawings(), page.rect
    if (
        len(lines) > 9000
    ):  # a large drawing makes the search slow, so only the part of the page above it is searched
        area = pymupdf.Rect(
            0,
            0,
            page.rect.width,
            sorted(d["rect"].y0 for d in lines)[len(lines) // 100],
        )
    tables = (
        [
            t
            for t in page.find_tables(clip=area).tables
            if t.row_count > 1 and t.col_count > 1
        ]
        if area.height > 60
        else []
    )
    marks = dots(page, lines)
    tables = [
        t
        for t in tables
        if not any(
            pymupdf.Rect(t.bbox).intersects(pymupdf.Rect(m["bbox"])) for m in marks
        )
    ]
    boxes = [pymupdf.Rect(t.bbox) for t in tables]
    blocks = []
    for x0, y0, x1, y1, text, *_ in page.get_text("blocks", sort=False):
        inside = any(
            b.contains(pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)) for b in boxes
        )
        if text.strip() and not text.startswith("<image") and not inside:
            blocks.append([round(x0), round(y0), round(x1), round(y1), text])
    rows = [cells_of(t.extract()) for t in tables]
    rows = [
        rebuilt(page, t) or r if broken(r) else r
        for t, r in zip(tables, rows, strict=False)
    ]
    found = [
        {"bbox": [round(v) for v in t.bbox], "rows": r}
        for t, r in zip(tables, rows, strict=False)
    ] + marks
    return {
        "page": n + 1,
        "height": page.rect.height,
        "blocks": blocks,
        "tables": found,
    }


def shape(s: str) -> str:
    """A line without its numbers, so that the footers of all pages are the same."""
    return re.sub(r"\d+", "#", " ".join(s.split()))


def plain(s: str) -> str:
    return re.sub(r"\W+", "", s).lower()


def name_of(path: str) -> str:
    """The short name of a document."""
    number = re.search(r"(im\d+)\.pdf$", path)
    return (
        number[1]
        if number
        else re.sub(r"[^a-z0-9]+", "-", Path(path).stem.lower()).strip("-")[:28]
    )


def first_lines(pages: list[dict], repeated: set[str]) -> dict[str, str]:
    """The first text of each line that is repeated on many pages."""
    lines: dict[str, str] = {}
    for p in pages:
        for b in p["blocks"]:
            if shape(b[4]) in repeated:
                lines.setdefault(shape(b[4]), " ".join(b[4].split()))
    return lines


def in_margin(b: tuple, height: float) -> bool:
    return len(b[4]) < 90 and (b[3] < 62 or b[1] > height - 62)


def headings(blocks: list[tuple], sections: list[tuple]) -> list[tuple[float, str]]:
    """Position and section of each heading that is found on a page."""
    heads = []
    for b in blocks:
        text = plain(b[4])
        hit = [
            t
            for _, t, k in sections
            if text == k or (text.endswith(k) and len(b[4]) < len(t) + 25)
        ]
        if hit:
            heads.append((b[1], hit[-1]))
    return heads


def section_at(heads: list[tuple[float, str]], y: float, before: str) -> str:
    """The section at this height of the page. `before` is the section in which the page begins."""
    return next((t for h, t in reversed(heads) if h <= y + 2), before)


def name_columns(rows: list[list[str]], caption: str) -> None:
    """Puts the name of the device into the header, e.g. "CSO ... ASN" above the columns 541, 621."""
    if named := re.search(
        r"\b([A-Z]{2,4})\s*(?:\.{3}|…|_[ _]*)\s*([A-Z]{2,4})\b",
        caption + "\n" + " ".join(rows[0]),
    ):
        rows[:3] = [
            [
                f"{named[1]} {c} {named[2]}"
                if j and re.fullmatch(r"\d{3,4}", c) and rows[i][0].startswith("Modell")
                else c
                for j, c in enumerate(r)
            ]
            for i, r in enumerate(rows[:3])
        ]


def in_parts(rows: list[list[str]], pages: int) -> list[list[list[str]]]:
    """A long table is stored in parts that repeat the header."""
    size = sum(len(c) for r in rows for c in r)
    if size <= 4000 and (len(rows) <= 45 or pages <= 80):
        return [rows]
    top = rows[
        : next(
            (i for i, r in enumerate(rows) if sum(bool(c) for c in r) > len(r) * 0.6),
            0,
        )
        + 1
    ]
    rest = rows[len(top) :]
    return [top + rest[k : k + 22] for k in range(0, len(rest), 22)]


def join_continued(tables: list[dict]) -> None:
    """A table that goes on after a page break has the same header and no caption."""
    for a, b in pairwise(tables):
        if (
            b["page"] == a["page"] + 1
            and b["rows"][0] == a["rows"][0]
            and not re.search(r"Tabelle|Abbildung", b["caption"])
        ):
            b |= {
                "continues": a.get("continues", a["id"]),
                "caption": a["caption"],
                "section": a["section"],
            }


def mark_used(out: list[dict], lang: str) -> None:
    """Translations of the same text are kept but not used."""
    has_lang = any(e["language"] == lang for e in out)
    for e in out:
        e["use"] = not has_lang or e["language"] in (lang, "?") or e["kind"] == "table"
        if e["kind"] == "table" and sum(
            bool(re.search(r"\.{8,}", " ".join(r))) for r in e["rows"]
        ) > 0.4 * len(e["rows"]):
            e["use"] = False  # a table of contents
        if (
            e["kind"] == "table"
            and len(
                {r[0] for r in e["rows"]}
                & {
                    "EN",
                    "DE",
                    "FR",
                    "ES",
                    "IT",
                    "NL",
                    "PT",
                    "BG",
                    "CS",
                    "DA",
                    "EL",
                    "FI",
                    "HU",
                    "PL",
                    "RO",
                    "SV",
                }
            )
            > 5
        ):
            e["use"] = False  # the same text in many languages
        if e["kind"] == "note" or (
            e["kind"] == "prose"
            and (len(e["text"]) < 120 or re.search(r"\.{8,}|(\s\.){6,}", e["text"]))
        ):
            e["use"] = False


def evidence(path: str, pages: list[dict], toc: list, lang: str) -> list[dict]:
    doc = name_of(path)
    seen = Counter(k for p in pages for k in {shape(b[4]) for b in p["blocks"]})
    repeated = {k for k, v in seen.items() if v >= max(4, len(pages) * 0.15)}
    sections = [(n, " ".join(t.split()), plain(t)) for _, t, n in toc if n > 0]
    current = ""
    out: list[dict] = []
    margins = first_lines(pages, repeated)

    def add(kind: str, page: int, bbox: list, text: str, **data) -> None:
        key = hashlib.sha256(f"{doc}|{page}|{bbox}|{text}".encode()).hexdigest()[:12]
        out.append(
            {
                "id": f"{doc}-{key}",
                "document": doc,
                "page": page,
                "bbox": bbox,
                "kind": kind,
                "section": current,
                "language": language(text),
                "text": text,
                **data,
            }
        )

    for p in pages:
        blocks = [
            b
            for b in p["blocks"]
            if shape(b[4]) not in repeated
            and not (len(pages) > 9 and in_margin(b, p["height"]))
        ]
        used = set()
        heads = headings(blocks, [s for s in sections if s[0] == p["page"]])
        before = current
        for t in p["tables"]:
            current = section_at(heads, t["bbox"][1], before)
            above = [
                b
                for b in blocks
                if b[3] <= t["bbox"][1] + 4 and t["bbox"][1] - b[3] < 60
            ]
            caption = join_lines(max(above, key=lambda b: b[3])[4]) if above else ""
            rows = [[join_lines(c).replace("\n", " ") for c in r] for r in t["rows"]]
            rows = [r for r in rows if any(r)]
            if len(rows) < 2:
                continue
            name_columns(rows, caption)
            parts = in_parts(rows, len(pages))
            begin = len(out)
            for k, part in enumerate(parts):
                add(
                    "table",
                    p["page"],
                    t["bbox"] + [k] if k else t["bbox"],
                    caption + "\n" + "\n".join(" | ".join(r) for r in part),
                    caption=caption,
                    rows=part,
                    **({"continues": out[begin]["id"]} if k else {}),
                )
        for i, b in enumerate(
            blocks
        ):  # figure caption plus the numbered legend below it
            if re.match(r"\s*(Abbildung|Figure|Bild)\s*\d+", b[4]):
                legend = [
                    c
                    for c in blocks[i + 1 :]
                    if c[1] >= b[1] and re.match(r"\s*([\d①-⑳]{1,2})\s*\n?\s*\D", c[4])
                ]
                text = join_lines(b[4]) + "".join(
                    "\n" + join_lines(c[4]).replace("\n", " ") for c in legend
                )
                current = section_at(heads, b[1], before)
                add("figure", p["page"], b[:4], text)
                used |= {i} | {blocks.index(c) for c in legend}
        text, spoken, current = (
            "",
            "?",
            section_at(heads, 0, before) if heads and heads[0][0] < 90 else before,
        )
        for i, b in enumerate(blocks):
            if i in used or len(re.findall(r"[A-Za-zÄÖÜäöüß]{3,}", b[4])) < 2:
                continue
            piece = join_lines(b[4])
            new, sec = language(piece), section_at(heads, b[1], before)
            if text and (
                len(text) + len(piece) > MAX
                or ("?" not in (new, spoken) and new != spoken)
                or (sec != current and len(text) > 300)
            ):
                add("prose", p["page"], [], text)
                text, spoken = "", "?"
            current = sec
            spoken = new if new != "?" else spoken
            text += ("\n" if text else "") + piece
        if text:
            add("prose", p["page"], [], text)
        current = heads[-1][1] if heads else before
    join_continued([e for e in out if e["kind"] == "table"])
    if margins:  # headers and footers are not read as prose, but they often hold the product name
        add(
            "note",
            1,
            [],
            "\n".join(margins[k] for k in sorted(margins, key=lambda k: -seen[k])[:12]),
        )
    mark_used(out, lang)
    return out


if __name__ == "__main__":
    target, lang, *paths = sys.argv[1:]
    jobs = [(p, n) for p in paths for n in range(len(pymupdf.open(p)))]
    with ProcessPoolExecutor(9) as pool:
        parts = list(pool.map(page_parts, jobs, chunksize=4))
    result = []
    for p in paths:
        pages = [x for (q, _), x in zip(jobs, parts, strict=False) if q == p]
        result += evidence(p, pages, pymupdf.open(p).get_toc(), lang)
    Path(target).write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in result)
    )
    for d in sorted({e["document"] for e in result}):
        mine = [e for e in result if e["document"] == d]
        print(
            d,
            "used",
            dict(Counter(e["kind"] for e in mine if e["use"])),
            "| not used",
            dict(Counter(e["language"] for e in mine if not e["use"])),
            "| characters used",
            sum(len(e["text"]) for e in mine if e["use"]),
        )
