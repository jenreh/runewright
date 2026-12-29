"""Step 1 for Word files. Turns .docx files into the same evidence records as read.py.

python -I read_word.py <evidence.jsonl> <folder with the same files as PDF, or none> <files>

Text and tables come from the Word file. The PDF of the same file gives the page numbers. If most of the text is in text
boxes, e.g. on slides, the boxes are paired by their position on the page, because Word stores them in any order."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from read import MAX, language

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
LIMIT = (
    60_000_000  # bytes of one XML part, so a manipulated file cannot fill the memory
)


def xml(z: zipfile.ZipFile, name: str) -> ET.Element | None:
    if name not in z.namelist() or z.getinfo(name).file_size > LIMIT:
        return None
    raw = z.read(name)
    if (
        b"<!DOCTYPE" in raw or b"<!ENTITY" in raw
    ):  # Word never writes these, and they can be used for attacks
        raise ValueError(f"{name} contains a DTD")
    return ET.fromstring(raw)  # noqa: S314  a DTD is refused above


def text_of(node: ET.Element) -> str:
    """Text of one paragraph without the text boxes in it, because they are read as paragraphs of their own."""
    out = []
    for c in node:
        if c.tag in (W + "txbxContent", MC + "Fallback", W + "del", W + "instrText"):
            continue
        if c.tag == W + "t":
            out.append(c.text or "")
        elif c.tag in (W + "tab", W + "br", W + "cr"):
            out.append(" ")
        elif c.tag == W + "noBreakHyphen":
            out.append("-")
        else:
            out.append(text_of(c))
    return "".join(out)


def boxes(node: ET.Element) -> list[ET.Element]:
    """Text boxes, each only once. Word stores a second copy of every box for old versions."""
    out = []
    for c in node:
        if c.tag == MC + "Fallback":
            continue
        out += [c] if c.tag == W + "txbxContent" else boxes(c)
    return out


def labelled(rows: list[list[str]]) -> list[str]:
    """Lines "label: value" if the table is a form in which every value follows a label with a colon. Otherwise an empty list."""
    lines, title = [], []
    for r in rows:
        cells = [c for c in dict.fromkeys(r) if c]
        if len(cells) == 1:
            title.append(cells[0])
        elif (
            cells
            and len(cells) % 2 == 0
            and all(c.rstrip().endswith(":") for c in cells[::2])
        ):
            lines += [f"{a} {b}" for a, b in zip(cells[::2], cells[1::2], strict=False)]
        elif cells:
            return []
    return title + lines if len(lines) > 1 else []


def table_rows(t: ET.Element) -> list[list[str]]:
    """Merged cells get the text of the merged area, so every row can be read alone."""
    rows: list[list[str]] = []
    for tr in t.iter(W + "tr"):
        row: list[str] = []
        for tc in tr.findall(W + "tc"):
            span = tc.find(f"{W}tcPr/{W}gridSpan")
            down = tc.find(f"{W}tcPr/{W}vMerge")
            cell = " ".join(
                filter(None, (" ".join(text_of(p).split()) for p in tc.iter(W + "p")))
            )
            if (
                down is not None
                and down.get(W + "val") != "restart"
                and not cell
                and rows
                and len(row) < len(rows[-1])
            ):
                cell = rows[-1][len(row)]
            row += [cell] * int(span.attrib[W + "val"] if span is not None else 1)
        if any(row):
            rows.append(row)
    width = max(map(len, rows), default=0)
    rows = [r + [""] * (width - len(r)) for r in rows]
    keep = [j for j in range(width) if any(r[j] for r in rows)]
    return [[r[j] for j in keep] for r in rows]


def styles(z: zipfile.ZipFile) -> dict[str | None, tuple[str, int]]:
    """Style id to (kind, level). The ids depend on the language of Word, the names do not."""
    out = {}
    root = xml(z, "word/styles.xml")
    for s in root.iter(W + "style") if root is not None else []:
        name = s.find(W + "name")
        name = (name.attrib[W + "val"] if name is not None else "").lower()
        if hit := re.match(r"(heading|toc) (\d)", name):
            out[s.get(W + "styleId")] = (hit.group(1), int(hit.group(2)))
        elif name == "title":
            out[s.get(W + "styleId")] = ("title", 0)
    return out


def items(body: ET.Element, kinds: dict) -> list[tuple[str, int, Any]]:
    """The document as a flat list of (kind, level, text or rows)."""
    out: list[tuple[str, int, Any]] = []

    def walk(parent: ET.Element) -> None:
        for e in parent:
            if e.tag == W + "p":
                style = e.find(f"{W}pPr/{W}pStyle")
                kind, level = kinds.get(
                    style.get(W + "val") if style is not None else "", ("text", 0)
                )
                line = " ".join(text_of(e).split())
                if kind == "text" and e.find(f"{W}pPr/{W}numPr") is not None:
                    kind = "list"
                if line:
                    out.append((kind, level, line))
                for b in boxes(e):
                    walk(b)
            elif e.tag == W + "tbl":
                rows = table_rows(e)
                if len(rows) > 1 and len(rows[0]) > 1:
                    out.append(("table", 0, rows))
                else:  # a table with one row or one column is only layout
                    out.extend(
                        ("text", 0, c) for r in rows for c in dict.fromkeys(r) if c
                    )
            elif e.tag in (W + "sdt", W + "sdtContent", W + "ins", W + "smartTag"):
                walk(e)

    walk(body)
    return out


def joined(parts: list[tuple[str, int, Any]]) -> list[tuple[str, int, Any]]:
    """Files that were converted from PDF split sentences. A line that goes on in lower case belongs to the line before."""
    out: list[tuple[str, int, Any]] = []
    for kind, level, x in parts:
        last = out[-1] if out else None
        if (
            kind == "text"
            and last
            and last[0] in ("text", "list")
            and re.match(r"[a-zäöüß(&]", x)
            and not re.search(r"[.:!?;]$", last[2])
        ):
            glue = (
                ""
                if re.search(r"[a-zäöüß]-$", last[2])
                and not x.startswith(("und ", "oder ", "and ", "or "))
                else " "
            )
            out[-1] = (
                last[0],
                last[1],
                (last[2][:-1] if not glue else last[2]) + glue + x,
            )
        else:
            out.append((kind, level, x))
    return out


LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
}
CONTENTS = (
    r"(?i)\W*(inhalt|inhaltsverzeichnis|inhaltsübersicht|(table of )?contents)\W*"
)


def words(parts: list[tuple[str, int, Any]]) -> Counter:
    """All words of the document. They show how a word is written if a line break has split it elsewhere."""
    texts = [
        x if isinstance(x, str) else " ".join(c for r in x for c in r)
        for _, _, x in parts
    ]
    return Counter(w.lower() for t in texts for w in re.findall(r"\w+(?:-\w+)*", t))


def whole(text: str, known: Counter) -> str:
    """Joins words that a conversion from PDF has split, e.g. "Mit- arbeiter". It keeps "Hin- und Rückflug"."""

    def glue(m: re.Match) -> str:
        a, b = m.groups()
        if b.lower() in (
            "und",
            "oder",
            "bzw",
            "sowie",
            "als",
            "and",
            "or",
            "to",
            "bis",
        ):
            return m.group(0)
        plain, dashed = known[(a + b).lower()], known[f"{a}-{b}".lower()]
        return (
            f"{a}-{b}"
            if dashed > plain
            or b[0].isupper()
            or a.lower() in ("non", "long", "short", "self")
            else a + b
        )

    return re.sub(r"(\w+)- (\w+)", glue, "".join(LIGATURES.get(c, c) for c in text))


def slides(pdf: Path) -> list[tuple[str, int, Any, int]]:
    """Boxes that lie side by side become the cells of a table row. Everything else is read from top to bottom."""
    import pymupdf

    out: list[tuple[str, int, Any, int]] = []
    for page in pymupdf.open(pdf):
        assert page.number is not None  # it is None only for a page without a file
        lines = [
            (
                pymupdf.Rect(n["bbox"]),
                "".join(s["text"] for s in n["spans"]).strip(),
                max(s["size"] for s in n["spans"]),
            )
            for b in page.get_text("dict")["blocks"]
            for n in b.get("lines", [])
        ]
        lines = sorted(
            (n for n in lines if re.search(r"\w", n[1]) and n[2] > 7),
            key=lambda n: (round(n[0].y0), n[0].x0),
        )
        fills = sorted(
            (
                d["rect"]
                for d in page.get_drawings()
                if d.get("fill")
                and d["rect"].width > 40
                and d["rect"].height > 12
                and d["rect"].get_area() < page.rect.get_area() / 3
            ),
            key=lambda r: r.get_area(),
        )
        cells: dict[tuple, list[str]] = {}
        free = []
        for box, text, size in lines:
            middle = (box.tl + box.br) / 2
            home = next((r for r in fills if r.contains(middle)), None)
            if home is None:
                free.append((size, text))
            else:
                cells.setdefault(tuple(round(v) for v in home), []).append(text)
        rows: list[list[tuple]] = []
        for c in sorted(cells, key=lambda c: (c[1] + c[3], c[0])):
            if rows and abs((rows[-1][0][1] + rows[-1][0][3]) - (c[1] + c[3])) < (
                c[3] - c[1]
            ):
                rows[-1].append(c)
            else:
                rows.append([c])
        pairs = [[" ".join(cells[c]) for c in sorted(r)] for r in rows if len(r) == 2]
        if free:
            title = max(free, key=lambda f: f[0])
            out.append(("heading", 1, title[1], page.number + 1))
            free.remove(title)
        out += [("text", 0, t, page.number + 1) for _, t in free]
        if len(pairs) > 2:
            out.append(("table", 0, [["", ""], *pairs], page.number + 1))
        out += [
            ("text", 0, " ".join(cells[c]), page.number + 1)
            for r in rows
            if len(r) != 2 or len(pairs) <= 2
            for c in r
        ]
    return out


def slug(path: str) -> str:
    path = unicodedata.normalize(
        "NFC", path
    )  # an umlaut in a file name can be stored in two ways
    name = re.sub(
        r"[^a-z0-9]+",
        "-",
        Path(path)
        .stem.lower()
        .translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})),
    ).strip("-")
    return name[:28].strip("-") + "-" + hashlib.sha256(name.encode()).hexdigest()[:4]


def number(out: list[dict], pdf: Path) -> None:
    """Finds the page on which each record begins."""
    import pymupdf

    flat = lambda t: re.sub(r"[\W_]+", "", t).lower()  # noqa: E731
    pages, last = [flat(p.get_text()) for p in pymupdf.open(pdf)], 0
    for e in out:
        if e["kind"] == "note" or e["page"]:
            continue
        text = flat(
            " ".join(c for r in e["rows"] for c in r)
            if e["kind"] == "table"
            else e["text"]
        )
        probes = [
            text[i : i + 24] for i in range(0, max(1, min(len(text), 700) - 23), 12)
        ]
        order = [*range(last, len(pages)), *range(last)]
        last = (
            max(
                order,
                key=lambda n: (
                    sum(q in pages[n] for q in probes[:12]) * 2
                    + sum(q in pages[n] for q in probes)
                ),
            )
            if probes
            else last
        )
        e["page"] = last + 1


class Records:
    """The records of one document. Lines are collected until a heading, a table or the size ends the passage."""

    def __init__(self, doc: str, file: str) -> None:
        self.doc, self.file = doc, file
        self.out: list[dict] = []
        self.trail: dict[int, str] = {}
        self.block: list[str] = []
        self.spoken = "?"
        self.place: int | None = None

    def add(self, kind: str, text: str, **data) -> None:
        name = f"{self.doc}|{len(self.out)}|{text}"
        key = hashlib.sha256(name.encode()).hexdigest()[:12]
        self.out.append(
            {
                "id": f"{self.doc}-{key}",
                "document": self.doc,
                "page": self.place,
                "bbox": [],
                "kind": kind,
                "section": " > ".join(self.trail[k] for k in sorted(self.trail)),
                "language": language(text),
                "text": text,
                "file": self.file,
                **data,
            }
        )

    def flush(self) -> None:
        if self.block:
            self.add("prose", "\n".join(self.block))
        self.block, self.spoken = [], "?"

    def turn_to(self, place: int | None) -> None:
        """A passage never goes over two pages."""
        if place != self.place:
            self.flush()
            self.place = place

    def heading(self, level: int, x: str) -> None:
        if sum(map(len, self.block)) > 80 or level <= 1:
            self.flush()
        elif self.block:
            self.block.append(x)
        above = {k: v for k, v in self.trail.items() if k < level}
        self.trail = above | {level: x[:120]}

    def table(self, x: list[list[str]]) -> None:
        last = self.block[-1] if self.block else ""
        caption = last if len(last) < 250 else ""
        self.flush()
        text = caption + "\n" + "\n".join(" | ".join(r) for r in x)
        self.add("table", text, caption=caption, rows=x)

    def text(self, kind: str, x: str) -> None:
        new, size = language(x), sum(map(len, self.block)) + len(x)
        if self.block and (
            (size > MAX and kind != "list")
            or size > MAX * 1.5
            or ("?" not in (new, self.spoken) and new != self.spoken)
        ):
            self.flush()
        self.spoken = new if new != "?" else self.spoken
        self.block.append(("- " if kind == "list" else "") + x)


def part(z: zipfile.ZipFile, name: str) -> ET.Element:
    """A part of the file that has to be there."""
    root = xml(z, name)
    if root is None:
        raise ValueError(f"{name} is missing or too large")
    return root


def size(e: ET.Element) -> int:
    return sum(len(t.text or "") for t in e.iter(W + "t"))


def content(
    path: str, pdf: Path | None
) -> tuple[list[tuple], list, bool, list[str], int]:
    """The parts of the document, their pages, whether most text is in boxes, the headers and footers, and the number of pictures."""
    with zipfile.ZipFile(path) as z:
        body = part(z, "word/document.xml").find(W + "body")
        assert body is not None
        boxed = bool(
            pdf
            and sum(map(size, boxes(body)))
            > 0.4 * (size(body) - sum(map(size, body.iter(MC + "Fallback"))))
        )
        if pdf and boxed:
            placed = slides(pdf)
            parts = [p[:3] for p in placed]
            places = [p[3] for p in placed]
        else:
            parts = joined(items(body, styles(z)))
            places = [None] * len(parts)
        known = words(parts)
        parts = [
            (
                k,
                n,
                whole(x, known)
                if isinstance(x, str)
                else [[whole(c, known) for c in r] for r in x],
            )
            for k, n, x in parts
        ]
        margins = [
            " ".join(text_of(p).split())
            for n in z.namelist()
            if re.match(r"word/(header|footer)\d*\.xml", n)
            for p in part(z, n).iter(W + "p")
        ]
        pictures = sum("/media/" in n for n in z.namelist())
    return parts, places, boxed, margins, pictures


def mark_used(out: list[dict]) -> str:
    """Each document is read in its main language."""
    main = Counter(
        e["language"] for e in out if e["kind"] == "prose" and e["language"] != "?"
    ).most_common(1)
    main = main[0][0] if main else "?"
    for e in out:
        e["use"] = e["kind"] == "table" or (
            e["kind"] == "prose"
            and e["language"] in (main, "?")
            and (
                len(e["text"]) >= 80
                or bool(re.search(r"(\w+\W+){4,}\w+[.!]$", e["text"]))
            )
        )
        e["main_language"] = main
    return main


def evidence(path: str, folder: Path | None) -> list[dict]:
    doc = slug(path)
    pdf = folder / f"{doc}.pdf" if folder and (folder / f"{doc}.pdf").exists() else None
    parts, places, boxed, margins, pictures = content(path, pdf)
    seen = Counter(
        x if isinstance(x, str) else json.dumps(x)
        for k, _, x in parts
        if k in ("text", "list", "table")
    )
    listed = {
        re.sub(r"[\W\d]+", "", x).lower() for k, _, x in parts if k == "heading"
    }  # a table of contents repeats these
    once: set[str] = set()
    contents = False
    records = Records(doc, Path(path).name)

    for (kind, level, x), here in zip(parts, places, strict=False):
        records.turn_to(here)
        if kind == "toc" or (
            kind != "table"
            and (
                re.search(r"\.{6,}\s*\d*$", x)
                or re.fullmatch(r"[\W\d]*", x)
                or seen[x] > 5
            )
        ):
            continue
        if (
            kind != "table" and re.fullmatch(CONTENTS, x)
        ):  # skip the table of contents up to the first line that is no heading of the document
            contents = True
            continue
        if (
            contents
            and kind in ("text", "list")
            and (re.search(r"\s\d+$", x) or re.sub(r"[\W\d]+", "", x).lower() in listed)
        ):
            continue
        if (
            contents
            and kind == "table"
            and sum(bool(re.search(r"(^|\D)\d{1,3}$", " ".join(r).strip())) for r in x)
            > len(x) * 0.6
        ):
            continue
        contents = False
        if (
            kind == "table" and seen[json.dumps(x)] > 2
        ):  # the same table on every page, e.g. owner and version, is read once
            if json.dumps(x) in once:
                continue
            once.add(json.dumps(x))
        if (
            kind == "table"
            and not boxed
            and sum(bool(c) for r in x for c in r) < len(x) * len(x[0]) * 0.4
        ):  # an empty form has no facts
            records.flush()
            form = "\n".join(" | ".join(c for c in r if c) for r in x)
            records.add("form", form, rows=x)
            continue
        if (
            kind == "table" and len(x) <= 8 and (labels := labelled(x))
        ):  # a small form, e.g. "Owner: HR | Version: 1.4", reads better as text
            records.flush()
            records.add("prose", "\n".join(labels))
            continue
        if kind in ("heading", "title"):
            records.heading(level, x)
        elif kind == "table":
            records.table(x)
        else:
            records.text(kind, x)
    records.flush()
    out = records.out
    if pdf:
        number(out, pdf)
    if margins := [m for m in dict.fromkeys(margins) if re.search(r"[A-Za-z]{3}", m)]:
        records.add("note", "\n".join(margins[:12]))
    main = mark_used(out)
    print(
        f"{doc:34} {main} used {dict(Counter(e['kind'] for e in out if e['use']))} not used {dict(Counter(e['kind'] + ' ' + e['language'] for e in out if not e['use']))} characters used {sum(len(e['text']) for e in out if e['use'])} pictures not read {pictures}"
    )
    return out


if __name__ == "__main__":
    target, folder, *paths = sys.argv[1:]
    Path(target).write_text(
        "\n".join(
            json.dumps(e, ensure_ascii=False)
            for p in paths
            for e in evidence(p, None if folder == "none" else Path(folder))
        )
    )
