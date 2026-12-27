"""Check the files of a release with runic itself."""

import warnings
from pathlib import Path

from runewright.exporting.domain import ReleaseError


def check_with_runic(folder: Path) -> None:
    """Load every file of *folder* the way runic does."""
    # Imported here, because runic.rag takes seconds to load.
    with warnings.catch_warnings():
        # runic imports PyMuPDF by its old name, which the user cannot change.
        warnings.filterwarnings("ignore", "The `fitz` API", FutureWarning)
        from runic.rag import load_ontology  # noqa: PLC0415
        from runic.rag.corrections import load_corrections  # noqa: PLC0415
        from runic.rag.exceptions import RagError  # noqa: PLC0415
        from runic.rag.tables import load_tables  # noqa: PLC0415

    try:
        spec = load_ontology(folder / "ontology.yaml")
        if (folder / "tables.yaml").exists():
            load_tables(folder / "tables.yaml", spec)
        if (folder / "corrections.jsonl").exists():
            load_corrections(folder / "corrections.jsonl")
    except RagError as exc:
        raise ReleaseError(f"runic cannot read the release: {exc}") from exc
