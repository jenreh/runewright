"""The commands ``runewright correct``."""

from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

from runewright.correcting.domain import (
    Action,
    Correction,
    CorrectionError,
    Fact,
    RelationRef,
    active,
    find_place,
    new_entry,
    parse_fact,
)
from runewright.correcting.repositories import FILE, append_entry, load_log
from runewright.evidence import EvidenceError, load_evidence
from runewright.ontology import Ontology, OntologyError, load_ontology

app = typer.Typer(
    help="Correct single facts by hand. A fact is 'Type:name', 'Type:name @ owner' "
    "or 'Type:name -RELATION-> Type:name'.",
    no_args_is_help=True,
)

One = Annotated[str, typer.Argument(help="A fact.")]
By = Annotated[str, typer.Option(help="Your id, e.g. user-07. Do not use a name.")]
Reason = Annotated[str, typer.Option(help="Why you correct this.")]
Quote = Annotated[str | None, typer.Option(help="Words of the document.")]
Document = Annotated[str | None, typer.Option(help="Document of the quote.")]
Page = Annotated[int | None, typer.Option(help="Page of the quote.")]
Values = Annotated[
    list[str] | None, typer.Option("--set", help="name=value, repeatable.")
]
Again = Annotated[bool, typer.Option(help="The fact has a correction already.")]
Log = Annotated[Path, typer.Option(help="The file of the corrections.")]
Spec = Annotated[Path, typer.Option(help="The ontology file.")]
Records = Annotated[Path, typer.Option(help="Evidence records, for the quote.")]

LOG = Path(FILE)
SPEC = Path("ontology.yaml")
RECORDS = Path("evidence.jsonl")


def _values(given: list[str] | None) -> dict[str, str]:
    pairs = [item.partition("=") for item in given or []]
    if any(not equals or not value for _, equals, value in pairs):
        raise CorrectionError("--set needs name=value")
    return {name: value for name, _, value in pairs}


def _save(
    action: Action,
    texts: list[str],
    *,
    by: str,
    reason: str,
    log: Path,
    ontology: Path = SPEC,
    quote: str | None = None,
    document: str | None = None,
    page: int | None = None,
    evidence: Path = RECORDS,
    values: list[str] | None = None,
    again: bool = False,
    withdraws: str | None = None,
) -> None:
    try:
        spec: Ontology | None = None
        facts: list[Fact] = []
        if action != "withdraw":
            spec = load_ontology(ontology)
            facts = [parse_fact(text, spec) for text in texts]
        source = None
        if quote:
            records = list(load_evidence(evidence).values())
            source = find_place(records, quote, document=document, page=page)
        entry = new_entry(
            load_log(log),
            spec,
            action,
            facts,
            day=datetime.now().astimezone().date(),
            by=by,
            values=_values(values),
            source=source,
            reason=reason,
            withdraws=withdraws,
            again=again,
        )
        append_entry(log, entry)
    except (CorrectionError, EvidenceError, OntologyError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    note = "" if source or action == "withdraw" else ", without a source"
    typer.echo(f"{log}: saved {entry.id}{note}")


@app.command()
def add(  # noqa: PLR0913 - Typer reads the options from the signature
    fact: One,
    *,
    by: By,
    reason: Reason = "",
    quote: Quote = None,
    document: Document = None,
    page: Page = None,
    values: Values = None,
    again: Again = False,
    log: Log = LOG,
    ontology: Spec = SPEC,
    evidence: Records = RECORDS,
) -> None:
    """A thing or a relation is missing."""
    _save(
        "add", [fact], by=by, reason=reason, quote=quote, document=document,
        page=page, values=values, again=again, log=log, ontology=ontology,
        evidence=evidence,
    )  # fmt: skip


@app.command()
def change(  # noqa: PLR0913 - Typer reads the options from the signature
    old: One,
    new: One,
    *,
    by: By,
    reason: Reason = "",
    quote: Quote = None,
    document: Document = None,
    page: Page = None,
    values: Values = None,
    again: Again = False,
    log: Log = LOG,
    ontology: Spec = SPEC,
    evidence: Records = RECORDS,
) -> None:
    """A name, a type, a value or one end of a relation is wrong."""
    _save(
        "change", [old, new], by=by, reason=reason, quote=quote, document=document,
        page=page, values=values, again=again, log=log, ontology=ontology,
        evidence=evidence,
    )  # fmt: skip


@app.command()
def remove(  # noqa: PLR0913 - Typer reads the options from the signature
    fact: One,
    *,
    by: By,
    reason: Reason = "",
    quote: Quote = None,
    document: Document = None,
    page: Page = None,
    again: Again = False,
    log: Log = LOG,
    ontology: Spec = SPEC,
    evidence: Records = RECORDS,
) -> None:
    """The fact is wrong."""
    _save(
        "remove", [fact], by=by, reason=reason, quote=quote, document=document,
        page=page, again=again, log=log, ontology=ontology, evidence=evidence,
    )  # fmt: skip


@app.command()
def confirm(  # noqa: PLR0913 - Typer reads the options from the signature
    fact: One,
    *,
    by: By,
    reason: Reason = "",
    quote: Quote = None,
    document: Document = None,
    page: Page = None,
    values: Values = None,
    again: Again = False,
    log: Log = LOG,
    ontology: Spec = SPEC,
    evidence: Records = RECORDS,
) -> None:
    """The fact is right."""
    _save(
        "confirm", [fact], by=by, reason=reason, quote=quote, document=document,
        page=page, values=values, again=again, log=log, ontology=ontology,
        evidence=evidence,
    )  # fmt: skip


@app.command()
def merge(
    stays: One,
    other: One,
    *,
    by: By,
    reason: Reason = "",
    again: Again = False,
    log: Log = LOG,
    ontology: Spec = SPEC,
) -> None:
    """Two things are the same. The first one stays."""
    _save(
        "merge", [stays, other], by=by, reason=reason, again=again, log=log,
        ontology=ontology,
    )  # fmt: skip


@app.command("keep-apart")
def keep_apart(
    one: One,
    other: One,
    *,
    by: By,
    reason: Reason = "",
    again: Again = False,
    log: Log = LOG,
    ontology: Spec = SPEC,
) -> None:
    """Two things share a name, but they are different."""
    _save(
        "keep_apart", [one, other], by=by, reason=reason, again=again, log=log,
        ontology=ontology,
    )  # fmt: skip


@app.command()
def withdraw(
    entry: Annotated[str, typer.Argument(help="Id of an earlier entry.")],
    *,
    by: By,
    reason: Reason = "",
    log: Log = LOG,
) -> None:
    """Take an earlier entry back."""
    _save("withdraw", [], by=by, reason=reason, log=log, withdraws=entry)


def _shown(fact: Fact, names: dict[str, str]) -> str:
    if isinstance(fact, RelationRef):
        relation = names.get(fact.relation, fact.relation)
        ends = _shown(fact.start, names), _shown(fact.end, names)
        return f"{ends[0]} -{relation}-> {ends[1]}"
    owner = f" @ {fact.within}" if fact.within else ""
    return f"{names.get(fact.type, fact.type)} {fact.name}{owner}"


def _line(entry: Correction, names: dict[str, str]) -> str:
    if entry.action == "withdraw":
        return f"{entry.id} withdraw {entry.withdraws}"
    if isinstance(entry.old, list):
        what = ", ".join(_shown(f, names) for f in entry.old)
    else:
        what = " to ".join(
            _shown(f, names) for f in (entry.old, entry.new) if f is not None
        )
    return f"{entry.id} {entry.action} {what}"


@app.command("list")
def list_entries(log: Log = LOG, ontology: Spec = SPEC) -> None:
    """Show all corrections."""
    try:
        entries = load_log(log)
        spec = load_ontology(ontology)
    except (CorrectionError, OntologyError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    names = {item.id: item.name for item in [*spec.types, *spec.relations]}
    standing = {e.id for e in active(entries)}
    for entry in entries:
        gone = entry.action != "withdraw" and entry.id not in standing
        typer.echo(_line(entry, names) + (" (withdrawn)" if gone else ""))
