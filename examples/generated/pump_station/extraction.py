# Generated from pump-station.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""What the small model reads and what it may answer."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

ThingType = Literal[
    'Equipment',
    'Component',
    'Material',
    'Building',
    'Storey',
    'Room',
    'Document',
    'Standard',
    'Other',
]
RelationType = Literal[
    'PART_OF',
    'DRIVEN_BY',
    'LOCATED_IN',
    'MADE_OF',
    'SHOWN_IN',
    'MUST_MEET',
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FoundThing(Strict):
    name: str
    type: ThingType
    quote: str


class FoundRelation(Strict):
    source: str
    rel_type: RelationType
    target: str
    quote: str


class Extraction(Strict):
    entities: list[FoundThing]
    relations: list[FoundRelation]


ONTOLOGY = (
    'Entity types:\n'
    '- Equipment: A machine, or a frame that carries machines, with its own tag number. A part inside a machine is a Component. Example: gearbox GB-7.\n'
    '- Component: A single part that is built into a machine and has no tag number. A machine with a tag number is Equipment. Example: coupling guard.\n'
    '- Material: What a part is made of, often given as a material number. Example: S235JR.\n'
    '- Building: A whole building. Example: workshop 3.\n'
    '- Storey: One level of a building. Example: second floor.\n'
    '- Room: A room or hall that people can enter. Example: hall 7.\n'
    '- Document: A drawing, manual, list or report. A published norm is a Standard. Example: drawing 0815-01.\n'
    '- Standard: A published norm that must be met. A single limit value is an attribute. Example: EN 10204.\n'
    '- Other: use this when no type fits.\n'
    '\n'
    'Allowed relations (source -> target). Use no others:\n'
    '- PART_OF: Component -> Equipment; Equipment -> Equipment. The source is built into or mounted on the target.\n'
    '- DRIVEN_BY: Equipment -> Equipment. The target supplies the motion.\n'
    '- LOCATED_IN: Equipment -> Room; Room -> Storey; Storey -> Building. The source is inside the target.\n'
    '- MADE_OF: Component -> Material; Equipment -> Material. The material of the source.\n'
    '- SHOWN_IN: Component -> Document; Equipment -> Document. The document shows or describes the source.\n'
    '- MUST_MEET: Component -> Standard; Equipment -> Standard. The standard applies to the source.\n'
    '\n'
    'These are attributes, never entities: Equipment.tag, Equipment.nominal_pressure [bar], Equipment.max_flow [m3/h], Component.diameter [mm], Component.minimum_life [h], Material.number, Material.tensile_strength [MPa], Room.number, Room.floor_area [m2], Document.number, Document.revision, Standard.number\n'
)
