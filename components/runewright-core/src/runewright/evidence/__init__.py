"""Evidence records: the regions of documents that a model reads."""

from runewright.evidence.domain import Evidence, EvidenceKind
from runewright.evidence.repositories import (
    EvidenceError,
    load_evidence,
    save_evidence,
)
