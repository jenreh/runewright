"""The commands ``runewright release`` and ``runewright export``."""

from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

from runewright.correcting import CorrectionError, load_log
from runewright.evidence import EvidenceError, load_evidence
from runewright.exporting import domain
from runewright.exporting.adapters import check_with_runic
from runewright.exporting.repositories import (
    copy_release,
    load_releases,
    write_release,
)
from runewright.ontology import OntologyError, load_ontology
from runewright.proposing import ProposalError, load_known, runic_tables
from runewright.testing import TestSetError, load_report

export_app = typer.Typer(help="Hand a release to other tools.", no_args_is_help=True)

Releases = Annotated[Path, typer.Option(help="Folder of the releases.")]
RELEASES = Path("releases")


def release(  # noqa: PLR0913 - Typer reads the options from the signature
    version: Annotated[str, typer.Argument(help="E.g. 1.0.0.")],
    *,
    ontology: Annotated[Path, typer.Option(help="The ontology file.")] = Path(
        "ontology.yaml"
    ),
    report: Annotated[
        Path | None, typer.Option(help="Report of 'runewright test'.")
    ] = None,
    anyway: Annotated[
        str, typer.Option(help="Release without a passed test, with this reason.")
    ] = "",
    evidence: Annotated[
        Path, typer.Option(help="Evidence records, for the tables.")
    ] = Path("evidence.jsonl"),
    corrections: Annotated[
        Path, typer.Option(help="The file of the corrections.")
    ] = Path("corrections.jsonl"),
    releases: Releases = RELEASES,
) -> None:
    """Freeze the ontology, the confirmed tables and the corrections."""
    try:
        domain.check_version(version)
        spec = load_ontology(ontology)
        if found := domain.errors(spec):
            raise domain.ReleaseError("\n".join(found))
        tested = load_report(report) if report else None
        missing = domain.untested(spec, tested)
        if missing and not anyway.strip():
            raise domain.ReleaseError(f"{missing}, or give a reason with --anyway")
        log = load_log(corrections)
        mappings = list(load_known(ontology.parent)[1].values())
        records = list(load_evidence(evidence).values()) if mappings else []
        tables, notes = runic_tables(spec, records, mappings)
        entry = domain.Release(
            version=version,
            number=max((r.number for r in load_releases(releases)), default=0) + 1,
            date=datetime.now().astimezone().date(),
            last_correction=log[-1].id if log else "",
            reason=anyway.strip() if missing else "",
            model=tested.model if tested else "",
        )
        text = domain.with_version(ontology.read_text(encoding="utf-8"), version)
        folder = write_release(
            releases,
            entry,
            ontology=text,
            tables=tables,
            log=corrections,
            check=check_with_runic,
        )
    except (
        domain.ReleaseError,
        CorrectionError,
        EvidenceError,
        OntologyError,
        ProposalError,
        TestSetError,
    ) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"released {folder}")
    for note in [*([missing] if missing else []), *domain.remarks(spec, log), *notes]:
        typer.echo(f"  {note}")


@export_app.command("runic")
def export_runic(
    out: Annotated[Path, typer.Option(help="The folder to write.")],
    version: Annotated[
        str | None, typer.Option("--release", help="Default: the newest one.")
    ] = None,
    force: Annotated[bool, typer.Option(help="Replace the files there.")] = False,
    releases: Releases = RELEASES,
) -> None:
    """Copy the files of a release that runic reads."""
    try:
        known = load_releases(releases)
        wanted = [r for r in known if version in (None, r.version)]
        if not wanted:
            what = f"release {version}" if version else "release yet"
            raise domain.ReleaseError(f"there is no {what} in {releases}")
        # An export over the project would replace the working files.
        if out.resolve() in (Path.cwd(), releases.resolve().parent):
            raise domain.ReleaseError(f"{out} is the folder of the project")
        chosen = wanted[-1]
        copied = copy_release(releases / chosen.version, out, force=force)
    except domain.ReleaseError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"{out}: version {chosen.version}, {', '.join(copied)}")
