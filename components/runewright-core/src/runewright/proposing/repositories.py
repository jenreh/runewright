"""Write the draft and read what a person confirmed."""

from pathlib import Path

import yaml
from pydantic import TypeAdapter, ValidationError

from runewright.ontology import dump_ontology
from runewright.proposing.domain import (
    KnownSubject,
    Proposal,
    ProposalError,
    TableMapping,
)

SUBJECTS = "subjects.yaml"
TABLES = "tables.yaml"
SUPPORT = "support.yaml"


def _load[T](path: Path, form: TypeAdapter[T], empty: T) -> T:
    if not path.exists():
        return empty
    try:
        return form.validate_python(yaml.safe_load(path.read_text("utf-8")) or empty)
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
        raise ProposalError(f"{path} cannot be read: {exc}") from exc


def load_known(
    folder: Path,
) -> tuple[dict[str, KnownSubject], dict[str, TableMapping]]:
    """Return the subjects and table mappings of an earlier proposal."""
    return (
        _load(folder / SUBJECTS, TypeAdapter(dict[str, KnownSubject]), {}),
        _load(folder / TABLES, TypeAdapter(dict[str, TableMapping]), {}),
    )


def _dump(path: Path, content: object) -> None:
    text = yaml.safe_dump(content, allow_unicode=True, sort_keys=False, width=88)
    path.write_text(text, encoding="utf-8")


def save_proposal(proposal: Proposal, ontology: Path) -> None:
    """Write the ontology file and, next to it, what it was made from."""
    folder = ontology.parent
    data = proposal.model_dump(mode="json", by_alias=True, exclude_none=True)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        ontology.write_text(dump_ontology(proposal.ontology), encoding="utf-8")
        _dump(folder / SUBJECTS, data["subjects"])
        _dump(folder / TABLES, data["tables"])
        _dump(folder / SUPPORT, data["support"])
    except OSError as exc:
        raise ProposalError(f"{folder} cannot be written: {exc}") from exc
