"""One region of a document, as in section 5 of the concept."""

from typing import Any, Literal

from pydantic import Field

from runewright.base import DomainModel


class Evidence(DomainModel):
    id: str
    document_id: str
    page: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    kind: Literal[
        "prose",
        "table",
        "column",
        "figure",
        "title_block",
        "parts_list",
        "room_label",
        "note",
    ]
    section: str = ""  # the headings above the region
    text: str
    data: dict[str, Any] = Field(default_factory=dict)
    image: str | None = None
    reader: str = ""
    checked: Literal["not_needed", "confirmed", "conflict", "open"] = "not_needed"
