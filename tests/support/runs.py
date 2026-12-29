"""Documents with invented passages, and a program that behaves like the reader.

It answers at once, needs no model and says what each answer would have cost.
"""

import re
from collections.abc import Callable, Sequence
from decimal import Decimal
from typing import Any

from pydantic import BaseModel
from runewright.evidence import Evidence
from runewright_runs.backend.models import Source
from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.proposing import _answer

PRICE = Decimal("0.02")
"""What one answer of the stand-in costs, in dollars."""

ONTOLOGY: dict[str, Any] = {
    "format": "runewright/1",
    "id": "pump-station",
    "version": "0.1.0",
    "main": "Pump",
    "types": [
        {
            "id": f"t{number}",
            "name": name,
            "label": {"en": name},
            "definition": definition,
            "status": "proposed",
        }
        for number, (name, definition) in enumerate(
            {"Pump": "A machine that moves water.", "Room": "A room."}.items(), start=1
        )
    ],
    "relations": [
        {
            "id": "r1",
            "name": "LOCATED_IN",
            "label": {"en": "stands in"},
            "pairs": [["Pump", "Room"]],
            "definition": "The pump is inside the room.",
            "status": "proposed",
        }
    ],
}

_NAME = re.compile(r"\b[PR]-\d+\b")


class StandIn:
    """Finds pumps like "P-1" and rooms like "R-1", and says that a pump stands in it."""

    name = "stand-in"

    def __init__(self, on_cost: Callable[[Decimal], None] = lambda _: None) -> None:
        self.on_cost = on_cost
        self.asked: list[str] = []
        self.before_answer: Callable[[int], Any] = lambda _: None
        """Gets the number of the call, e.g., to let it fail."""

    async def ask[T: BaseModel](  # noqa: PLR0917 - the signature of a model
        self,
        instructions: str,
        text: str,
        output_type: type[T],
        run: int,  # noqa: ARG002
        earlier: Sequence[tuple[BaseModel, str]] = (),  # noqa: ARG002
    ) -> T | None:
        self.asked.append(text)
        self.before_answer(len(self.asked))
        self.on_cost(PRICE)
        name = output_type.__name__
        if "entities" in output_type.model_fields:
            answer = _found(text)
        elif name == "PassageAnswer":
            answer = _noticed(text)
        else:
            answer = _answer(name, instructions, text)
        if "attributes" in str(output_type.model_json_schema()):
            for each in answer.get("entities", []):
                each["attributes"] = []
        return output_type.model_validate(answer)


def _names(text: str) -> tuple[list[str], list[str], str]:
    """Return the pumps, the rooms and the sentence with the first pump."""
    names = list(dict.fromkeys(_NAME.findall(text)))
    pumps = [name for name in names if name.startswith("P")]
    rooms = [name for name in names if name.startswith("R")]
    # The heading above a passage can have the same words, but it is no quote of it.
    lines = [line for line in text.splitlines() if pumps[0] in line]
    return pumps, rooms, lines[-1]


def _found(text: str) -> dict[str, Any]:
    """Return what a passage says, in the words of the ontology."""
    pumps, rooms, sentence = _names(text)
    types = dict.fromkeys(pumps, "Pump") | dict.fromkeys(rooms, "Room")
    return {
        "entities": [{"name": n, "type": t, "quote": n} for n, t in types.items()],
        "relations": [
            {
                "source": pumps[0],
                "rel_type": "LOCATED_IN",
                "target": room,
                "quote": sentence,
            }
            for room in rooms
        ],
    }


def _noticed(text: str) -> dict[str, Any]:
    """Return what a passage says before there is an ontology."""
    pumps, rooms, sentence = _names(text)
    kinds = dict.fromkeys(pumps, "pump") | dict.fromkeys(rooms, "room")
    return {
        "things": [{"name": n, "kind": k, "quote": n} for n, k in kinds.items()],
        "relations": [
            {
                "source": pumps[0],
                "relation": "STANDS_IN",
                "target": room,
                "quote": sentence,
            }
            for room in rooms
        ],
    }


class Documents:
    """Two documents with five passages, as another package would return them."""

    def __init__(self) -> None:
        self.records = [
            Evidence(
                id=f"{document}-{number}",
                document_id=document,
                page=number,
                kind="prose",
                text=f"Pump P-{number} stands in room R-{number}.",
            )
            for document, numbers in (("manual.pdf", (1, 2, 3)), ("list.pdf", (4, 5)))
            for number in numbers
        ]
        self.listed = [
            Source(
                id=id_,
                name=name,
                subject=name.partition(".")[0].capitalize(),
                language="en",
                pages=count,
                passages=count,
            )
            for id_, name, count in ((1, "manual.pdf", 3), (2, "list.pdf", 2))
        ]
        self.listed.append(Source(id=3, name="plan.png", pages=1))

    async def find(self, _: AsyncSession, __: int) -> Sequence[Source]:
        return self.listed

    async def count_characters(self, _: AsyncSession, __: int) -> dict[int, int]:
        return {each.id: 30 * each.passages for each in self.listed}

    async def evidence(
        self, _: AsyncSession, __: int, documents: Sequence[int]
    ) -> Sequence[Evidence]:
        names = {each.name for each in self.listed if each.id in documents}
        return [record for record in self.records if record.document_id in names]
