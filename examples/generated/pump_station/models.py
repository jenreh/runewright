# Generated from pump-station.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""Classes of the graph. The ontology defines the things and relations, and the content nodes are always the same."""
from __future__ import annotations

import contentgraph as content
from runic import ogm

# Content nodes: every thing and every relation leads to these

ContentDocument = content.ContentDocument
ContentSection = content.ContentSection
ContentPage = content.ContentPage
Chunk = content.Chunk
Thing = content.Thing
Mention = content.Mention


# Relations


class PartOfEdge(content.Fact, type='PART_OF'):
    """The source is built into or mounted on the target. Allowed: Component to Equipment; Equipment to
    Equipment."""


class DrivenByEdge(content.Fact, type='DRIVEN_BY'):
    """The target supplies the motion. Allowed: Equipment to Equipment."""


class LocatedInEdge(content.Fact, type='LOCATED_IN'):
    """The source is inside the target. Allowed: Equipment to Room; Room to Storey; Storey to Building."""


class MadeOfEdge(content.Fact, type='MADE_OF'):
    """The material of the source. Allowed: Component to Material; Equipment to Material."""


class ShownInEdge(content.Fact, type='SHOWN_IN'):
    """The document shows or describes the source. Allowed: Component to Document; Equipment to Document."""


class MustMeetEdge(content.Fact, type='MUST_MEET'):
    """The standard applies to the source. Allowed: Component to Standard; Equipment to Standard."""


# Things


class Equipment(Thing, labels=['Entity', 'Equipment'], primary_label="Entity"):
    """A machine, or a frame that carries machines, with its own tag number. A part inside a machine is a
    Component."""

    tag: str | None = None
    nominal_pressure: float | None = None  # 'bar'
    max_flow: float | None = None  # 'm3/h'
    part_of: list[Equipment] = ogm.Relation(relationship='PART_OF', direction="OUTGOING", target='Equipment', edge_model='PartOfEdge')
    driven_by: list[Equipment] = ogm.Relation(relationship='DRIVEN_BY', direction="OUTGOING", target='Equipment', edge_model='DrivenByEdge')
    located_in: list[Room] = ogm.Relation(relationship='LOCATED_IN', direction="OUTGOING", target='Room', edge_model='LocatedInEdge')
    made_of: list[Material] = ogm.Relation(relationship='MADE_OF', direction="OUTGOING", target='Material', edge_model='MadeOfEdge')
    shown_in: list[Document] = ogm.Relation(relationship='SHOWN_IN', direction="OUTGOING", target='Document', edge_model='ShownInEdge')
    must_meet: list[Standard] = ogm.Relation(relationship='MUST_MEET', direction="OUTGOING", target='Standard', edge_model='MustMeetEdge')


class Component(Thing, labels=['Entity', 'Component'], primary_label="Entity"):
    """A single part that is built into a machine and has no tag number. A machine with a tag number is
    Equipment."""

    diameter: float | None = None  # 'mm'
    minimum_life: float | None = None  # 'h'
    part_of: list[Equipment] = ogm.Relation(relationship='PART_OF', direction="OUTGOING", target='Equipment', edge_model='PartOfEdge')
    made_of: list[Material] = ogm.Relation(relationship='MADE_OF', direction="OUTGOING", target='Material', edge_model='MadeOfEdge')
    shown_in: list[Document] = ogm.Relation(relationship='SHOWN_IN', direction="OUTGOING", target='Document', edge_model='ShownInEdge')
    must_meet: list[Standard] = ogm.Relation(relationship='MUST_MEET', direction="OUTGOING", target='Standard', edge_model='MustMeetEdge')


class Material(Thing, labels=['Entity', 'Material'], primary_label="Entity"):
    """What a part is made of, often given as a material number."""

    number: str | None = None
    tensile_strength: float | None = None  # 'MPa'


class Place(Thing, labels=['Entity', 'Place'], primary_label="Entity"):
    """A part of a building or site."""


class Document(Thing, labels=['Entity', 'Document'], primary_label="Entity"):
    """A drawing, manual, list or report. A published norm is a Standard."""

    number: str | None = None
    revision: str | None = None


class Standard(Thing, labels=['Entity', 'Standard'], primary_label="Entity"):
    """A published norm that must be met. A single limit value is an attribute."""

    number: str | None = None


class Building(Place, labels=['Entity', 'Place', 'Building'], primary_label="Entity"):
    """A whole building."""


class Storey(Place, labels=['Entity', 'Place', 'Storey'], primary_label="Entity"):
    """One level of a building."""

    located_in: list[Building] = ogm.Relation(relationship='LOCATED_IN', direction="OUTGOING", target='Building', edge_model='LocatedInEdge')


class Room(Place, labels=['Entity', 'Place', 'Room'], primary_label="Entity"):
    """A room or hall that people can enter."""

    number: str | None = None
    floor_area: float | None = None  # 'm2'
    located_in: list[Storey] = ogm.Relation(relationship='LOCATED_IN', direction="OUTGOING", target='Storey', edge_model='LocatedInEdge')


THINGS = [Place, Equipment, Component, Material, Building, Storey, Room, Document, Standard]
RELATIONS = [PartOfEdge, DrivenByEdge, LocatedInEdge, MadeOfEdge, ShownInEdge, MustMeetEdge]
ALL = [*content.CONTENT, *THINGS, *RELATIONS]
