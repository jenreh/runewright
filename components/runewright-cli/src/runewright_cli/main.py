"""The command line of Runewright."""

import asyncio
import json
from pathlib import Path
from typing import Annotated

import typer
from runewright.configuration import local_model_hosts, quiet_libraries
from runewright.evidence import EvidenceError, load_evidence, save_evidence
from runewright.models import (
    CallStore,
    ModelError,
    Profile,
    StructuredModel,
    build_model,
)
from runewright.ontology import (
    Change,
    Ontology,
    OntologyError,
    diff_ontologies,
    find_problems,
    load_ontology,
    output_model,
)
from runewright.project import ProjectError, create_project, load_project
from runewright.proposing import ProposalError, load_known, propose, save_proposal
from runewright.reading import (
    PDF_LIBRARY,
    ROOM_PATTERN,
    Parser,
    PdfLibrary,
    ReadingError,
    read_documents,
)
from runewright.testing import (
    Report,
    TestSetError,
    compare,
    evaluate,
    load_report,
    load_testset,
    save_report,
)
from runewright.testing.domain import Half

from runewright_cli import correcting, exporting

app = typer.Typer(
    help="Build ontologies from documents.",
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)
ontology_app = typer.Typer(help="Work with ontology files.", no_args_is_help=True)
app.add_typer(ontology_app, name="ontology")
app.add_typer(correcting.app, name="correct")
app.add_typer(exporting.export_app, name="export")
app.command()(exporting.release)

File = Annotated[Path, typer.Argument(help="An ontology file.")]


def _fail(message: object) -> typer.Exit:
    typer.echo(str(message), err=True)
    return typer.Exit(1)


def _load(path: Path) -> Ontology:
    try:
        return load_ontology(path)
    except OntologyError as exc:
        raise _fail(exc) from exc


@ontology_app.command()
def check(
    paths: Annotated[list[Path], typer.Argument(help="Ontology files.")],
) -> None:
    """Check the format and the structure of ontology files."""
    failed = False
    for path in paths:
        try:
            ontology = load_ontology(path)
        except OntologyError as exc:
            typer.echo(str(exc), err=True)
            failed = True
            continue
        findings = find_problems(ontology)
        summary = f"{len(ontology.types)} types, {len(ontology.relations)} relations"
        count = len(findings)
        problems = f"{count or 'no'} problem{'' if count == 1 else 's'}"
        typer.echo(f"{path}: {summary}, {problems}")
        for finding in findings:
            typer.echo(f"  {finding.severity}: {finding.message}")
        failed = failed or any(f.severity == "error" for f in findings)
    if failed:
        raise typer.Exit(1)


@ontology_app.command()
def card(path: File) -> None:
    """Show the text about the ontology that the model reads."""
    typer.echo(_load(path).card())


@ontology_app.command()
def schema(path: File) -> None:
    """Show the JSON schema of the answer that the model must give."""
    typer.echo(json.dumps(output_model(_load(path)).model_json_schema(), indent=2))


def _line(change: Change) -> str:
    line = f"{change.action} {change.kind} "
    line += f"{change.old_name} to {change.name}" if change.old_name else change.name
    if change.fields:
        line += f" ({', '.join(f.rstrip('_') for f in change.fields)})"
    return line + (", needs a new reading" if change.needs_reading else "")


@ontology_app.command()
def diff(old: File, new: File) -> None:
    """Compare two versions of an ontology."""
    changes = diff_ontologies(_load(old), _load(new))
    for change in changes:
        typer.echo(_line(change))
    if not changes:
        typer.echo("no changes")


def _show(report: Report) -> None:
    typer.echo(
        f"{report.ontology} {report.version}, {report.model}: {report.passages} "
        f"passages of the half {report.half}, {report.runs} runs, "
        f"{report.readings} joined readings"
    )
    for m in report.measures:
        ratio = m.code == "split_things"
        value = "no data" if m.value is None else f"{m.value:.3f}"
        limit = ""
        if m.value is not None and not ratio:
            value = f"{m.value:.1%}"
        if m.limit is not None:
            number = f"{m.limit:.2f}" if ratio else f"{m.limit:.0%}"
            limit = f"{'>=' if m.at_least else '<='} {number}"
        state = {True: "ok", False: "not met", None: ""}[m.met] if limit else ""
        typer.echo(f"  {m.label:<34}{value:>8}  {limit:<9} {state}".rstrip())
    if report.failed:
        typer.echo(f"{report.failed} readings failed: the answer was not valid")
    if report.suggestions:
        typer.echo("Suggestions:")
        for suggestion in report.suggestions:
            typer.echo(f"  - {suggestion.message}")


def _profile(wanted: Profile | None) -> Profile:
    """Return the profile of the project here, which an option cannot change."""
    try:
        project = load_project(Path.cwd())
    except ProjectError as exc:
        raise _fail(exc) from exc
    if project is None:
        return wanted or "cloud"
    if wanted and wanted != project.profile:
        raise _fail(f"this project has the profile {project.profile}")
    return project.profile


@app.command("new")
def new_project(
    name: Annotated[str, typer.Argument(help="Name and folder of the project.")],
    profile: Annotated[Profile, typer.Option(help="Where the model runs.")] = "cloud",
    language: Annotated[
        list[str] | None, typer.Option(help="Language of the documents, repeatable.")
    ] = None,
    customer_agreed: Annotated[
        bool, typer.Option(help="The customer agreed to a hosted model.")
    ] = False,
) -> None:
    """Create the folder of a new project."""
    try:
        folder = create_project(
            Path.cwd(),
            name,
            profile,
            language or ["en"],
            customer_agreed=customer_agreed,
        )
    except ProjectError as exc:
        raise _fail(exc) from exc
    typer.echo(f"created {folder}")


@app.command("read")
def read_files(
    paths: Annotated[list[Path], typer.Argument(help="Files and folders to read.")],
    *,
    out: Annotated[Path, typer.Option(help="The evidence file to write.")] = Path(
        "evidence.jsonl"
    ),
    chunk_size: Annotated[
        int, typer.Option(min=200, help="Characters of a passage at most.")
    ] = 1200,
    room_pattern: Annotated[
        str | None, typer.Option(help="How a room number on a plan looks, a regex.")
    ] = None,
    pdf_library: Annotated[
        PdfLibrary, typer.Option(help="Reads drawings. pymupdf is AGPL.")
    ] = PDF_LIBRARY,
    parser: Annotated[
        Parser, typer.Option(help="docling also finds tables in PDF text.")
    ] = "native",
    cache: Annotated[
        Path, typer.Option(help="Folder of the documents that docling converted.")
    ] = Path(".runewright/documents"),
) -> None:
    """Read documents into evidence records. No model is called."""
    try:
        result = read_documents(
            paths,
            chunk_size=chunk_size,
            room_pattern=room_pattern or ROOM_PATTERN,
            pdf_library=pdf_library,
            parser=parser,
            cache=cache,
        )
        save_evidence(result.records, out)
    except (ReadingError, EvidenceError) as exc:
        raise _fail(exc) from exc
    for d in result.documents:
        typer.echo(f"{d.document_id}: {d.passages} passages, {d.tables} tables")
    typer.echo(f"{len(result.records)} records written to {out}")
    for line in result.review:
        typer.echo(line)
    for warning in result.warnings:
        typer.echo(f"warning: {warning}", err=True)
    for error in result.errors:
        typer.echo(error, err=True)
    if result.errors:
        raise typer.Exit(1)


@app.command("propose")
def propose_draft(  # noqa: PLR0917 - Typer reads the options from the signature
    evidence: Annotated[
        Path, typer.Argument(help="Evidence records, JSON lines.")
    ] = Path("evidence.jsonl"),
    out: Annotated[Path, typer.Option(help="The ontology file to write.")] = Path(
        "ontology.yaml"
    ),
    model: Annotated[str | None, typer.Option(help="Name of the model.")] = None,
    base_url: Annotated[
        str | None, typer.Option(help="Address of a local model.")
    ] = None,
    cache: Annotated[Path, typer.Option(help="Folder of the stored answers.")] = Path(
        ".runewright/cache"
    ),
    passages: Annotated[
        int | None, typer.Option(min=1, help="Read at most so many passages.")
    ] = None,
    force: Annotated[bool, typer.Option(help="Replace the ontology file.")] = False,
) -> None:
    """Propose a draft ontology for the questions of the project."""
    quiet_libraries()
    try:
        project = load_project(Path.cwd())
    except ProjectError as exc:
        raise _fail(exc) from exc
    if project is None:
        raise _fail("there is no project here: create one with 'runewright new'")
    if out.exists() and not force:
        raise _fail(f"{out} exists already, replace it with --force")
    try:
        subjects, tables = load_known(out.parent)
        chosen, name = build_model(
            project.profile, model, base_url, local_model_hosts()
        )
        result = asyncio.run(
            propose(
                project.name,
                project.languages,
                project.questions,
                list(load_evidence(evidence).values()),
                StructuredModel(chosen, name, CallStore(cache)),
                subjects=subjects,
                tables=tables,
                passages=passages,
            )
        )
        save_proposal(result, out)
    except* (EvidenceError, ModelError, ProposalError) as group:
        for problem in _leaves(group):
            typer.echo(str(problem), err=True)
        raise typer.Exit(1) from group
    draft = result.ontology
    typer.echo(f"{out}: {len(draft.types)} types, {len(draft.relations)} relations")
    for note in result.notes:
        typer.echo(f"  {note}")
    typer.echo(
        "Check subjects.yaml and tables.yaml. Set 'confirmed: true' to keep an entry."
    )


@app.command("test")
def model_test(  # noqa: PLR0917 - Typer reads the options from the signature
    ontology: File,
    evidence: Annotated[Path, typer.Argument(help="Evidence records, JSON lines.")],
    testset: Annotated[Path, typer.Argument(help="The marked passages.")],
    profile: Annotated[
        Profile | None,
        typer.Option(help="Where the model runs. A project has its own."),
    ] = None,
    model: Annotated[str | None, typer.Option(help="Name of the model.")] = None,
    base_url: Annotated[
        str | None, typer.Option(help="Address of a local model.")
    ] = None,
    runs: Annotated[int, typer.Option(min=1, help="Repeated runs of the test.")] = 3,
    readings: Annotated[
        int, typer.Option(min=1, help="Readings of a passage joined in each run.")
    ] = 2,
    half: Annotated[
        Half, typer.Option(help="Keep 'confirm' to check an improvement.")
    ] = "improve",
    cache: Annotated[Path, typer.Option(help="Folder of the stored answers.")] = Path(
        ".runewright/cache"
    ),
    report: Annotated[Path | None, typer.Option(help="Write the report here.")] = None,
    baseline: Annotated[
        Path | None, typer.Option(help="Report of the version before.")
    ] = None,
) -> None:
    """Test an ontology with a model. Exit code 1 if a limit is missed."""
    quiet_libraries()
    profile = _profile(profile)
    try:
        earlier = load_report(baseline) if baseline else None
        chosen, name = build_model(profile, model, base_url, local_model_hosts())
        result = asyncio.run(
            evaluate(
                _load(ontology),
                load_evidence(evidence),
                load_testset(testset),
                StructuredModel(chosen, name, CallStore(cache)),
                half=half,
                runs=runs,
                readings=readings,
            )
        )
    except* (EvidenceError, ModelError, TestSetError) as group:
        for problem in _leaves(group):
            typer.echo(str(problem), err=True)
        raise typer.Exit(1) from group
    _show(result)
    if report:
        save_report(result, report)
    fallen = compare(earlier, result) if earlier else []
    for line in fallen:
        typer.echo(line)
    if fallen or not result.passed:
        raise typer.Exit(1)


def _leaves(group: BaseExceptionGroup) -> list[BaseException]:
    """Return each different error once, also from nested groups."""
    found: dict[str, BaseException] = {}
    for error in group.exceptions:
        inner = _leaves(error) if isinstance(error, BaseExceptionGroup) else [error]
        found |= {str(e): e for e in inner}
    return list(found.values())
