"""One region of a document, as in section 5 of the concept."""

from typing import Any, Literal

from pydantic import Field

from runewright.base import DomainModel

type EvidenceKind = Literal[
    "prose",
    "table",
    "column",
    "figure",
    "title_block",
    "parts_list",
    "room_label",
    "note",
]


class Evidence(DomainModel):
    id: str
    document_id: str
    page: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    kind: EvidenceKind
    section: str = ""  # the headings above the region
    text: str
    data: dict[str, Any] = Field(default_factory=dict)
    image: str | None = None
    reader: str = ""
    source_hash: str = ""  # SHA-256 of the file, to see that it changed
    checked: Literal["not_needed", "confirmed", "conflict", "open"] = "not_needed"
