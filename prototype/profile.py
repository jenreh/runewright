"""Step 0. The small model proposes the words that the later prompts use for these documents. A person can correct them in the project file."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from llm import SPENT, TEXT, ask_sure, obj
from project import LANGUAGE, read

PROFILE = """You prepare the analysis of a set of documents of one customer. You see the questions of the project and the beginning of each document. Describe what kind of documents these are. English prompts will use your words, so write every answer in English. Only alias and the invented table title are in the main language of the documents. Keep each answer short.
- document: the kind of document in simple English, singular, lower case, e.g. technical manual, court decision, recipe. Use a term that fits most documents. documents: the plural.
- subject: what one document is about, in simple English, singular, lower case, e.g. product for a manual, case for a court decision, dish for a recipe. If the document sets rules itself, the subject is the document, e.g. contract.
- alias: the one general expression that these documents use most for their own subject in place of its name, e.g. das Gerät.
- values: a general English term for the facts with a number in these documents, plural or uncountable, e.g. technical data, quantities, deadlines and fines.
- value: one typical amount from the documents, only the digits and the unit, e.g. 24 V.
- named_values: the word "named", the term from values, and one example, e.g. named technical values, e.g. a supply voltage of 24 V.
- shared: two or three names that mean the same thing in every document, e.g. the norm IEC 60529, a named computer program or an article number.
- own: a name that occurs in many documents but means a different thing in each of them, as a clause, e.g. the supply voltage or the terminal A1 of one product is not the one of the other product.
- part: something that a table in these documents could be about although it is not the subject of the document, with an invented table title, e.g. the module in "Datenblatt AB-12".
All examples above are from other domains. Use examples that fit these documents."""
KEYS = (
    "document",
    "documents",
    "subject",
    "alias",
    "values",
    "value",
    "named_values",
    "shared",
    "own",
    "part",
)

if __name__ == "__main__":
    run = Path(sys.argv[1])
    project = read(run, "project.yaml")
    records = [json.loads(x) for x in (run / "evidence.jsonl").read_text().splitlines()]
    docs = sorted({e["document"] for e in records})

    def start(d: str) -> str:
        used = [e["text"] for e in records if e["document"] == d and e["use"]]
        return "\n".join(used)[:900]

    text = (
        "Main language: "
        + LANGUAGE[project["language"]]
        + "\n\nQuestions:\n"
        + "\n".join("- " + q["text"] for q in project["questions"])
    )
    out = ask_sure(
        PROFILE,
        obj(**dict.fromkeys(KEYS, TEXT)),
        text
        + "".join(
            f"\n\n=== document {i}\n{start(d)}" for i, d in enumerate(docs[:16], 1)
        ),
        int(sys.argv[2]) if len(sys.argv) > 2 else 0,
    )
    out = {k: v.strip().rstrip(".") for k, v in out.items()} | {"short": "document"}
    (run / "profile.yaml").write_text(
        "# Proposed by the small model with profile.py.\n"
        + yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=200)
    )
    print(yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=200), SPENT)
