# Generated from sick-manuals.ontology.yaml, version 0.5.0. Do not edit. Run the generator again after a change of the ontology.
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


class HasComponentEdge(content.Fact, type='HAS_COMPONENT'):
    """A device contains a built-in part that has no article number of its own. Allowed: Device to
    Component."""


class ConsistsOfDeviceEdge(content.Fact, type='CONSISTS_OF_DEVICE'):
    """A safety system or complete unit is composed of separately orderable devices. Allowed: Device to
    Device."""


class HasAccessoryEdge(content.Fact, type='HAS_ACCESSORY'):
    """A device can be extended or mounted with a separately sold accessory. Allowed: Device to Accessory."""


class CompliesWithEdge(content.Fact, type='COMPLIES_WITH'):
    """A device meets a published standard or directive, or the value of a specification is stated
    according to it. Allowed: Device to Standard; Specification to Standard."""


class HasSpecificationEdge(content.Fact, type='HAS_SPECIFICATION'):
    """A thing has a named technical value or setting, such as supply voltage or protection class. Allowed:
    Device to Specification; Accessory to Specification; Interface to Specification; Component to
    Specification."""


class HasIndicatorEdge(content.Fact, type='HAS_INDICATOR'):
    """A device has an LED or display that shows its status to the user. Allowed: Device to Indicator."""


class SignalsFaultEdge(content.Fact, type='SIGNALS_FAULT'):
    """An indicator lights up or displays an error state of the device. Allowed: Indicator to Fault."""


class ResolvesFaultEdge(content.Fact, type='RESOLVES_FAULT'):
    """A defined procedure removes the cause of a fault or performs the required reset. Allowed: Procedure
    to Fault."""


class HasInterfaceEdge(content.Fact, type='HAS_INTERFACE'):
    """A device exposes a physical port, signal input or protocol for exchanging data or signals. Allowed:
    Device to Interface."""


class HasSoftwareEdge(content.Fact, type='HAS_SOFTWARE'):
    """A device runs or is configured by a firmware, software module or license. Allowed: Device to
    Software."""


class CausesHazardEdge(content.Fact, type='CAUSES_HAZARD'):
    """A task performed on a device can create a danger for people. Allowed: Procedure to Hazard; Device to
    Hazard."""


class IsAuthorizedToPerformEdge(content.Fact, type='IS_AUTHORIZED_TO_PERFORM'):
    """A role is permitted to carry out a given task on a device. Allowed: Role to Procedure."""


class HasFaultEdge(content.Fact, type='HAS_FAULT'):
    """The fault can occur on this device. Allowed: Device to Fault; Accessory to Fault."""


class PerformedOnEdge(content.Fact, type='PERFORMED_ON'):
    """The task is carried out on this device or accessory. Allowed: Procedure to Device; Procedure to
    Accessory."""


# Things


class Device(Thing, labels=['Entity', 'Device'], primary_label="Entity"):
    """A product, machine, controller or complete safety system that is installed as one unit, from SICK or
    another maker, such as a sensor, a sensor pair, a camera, a safety controller or a PLC. Accessory: a
    part that is added to a device, such as a bracket or an external light. Component: a part built into
    a device."""

    article_number: str | None = None
    type_code: str | None = None
    has_component: list[Component] = ogm.Relation(relationship='HAS_COMPONENT', direction="OUTGOING", target='Component', edge_model='HasComponentEdge')
    consists_of_device: list[Device] = ogm.Relation(relationship='CONSISTS_OF_DEVICE', direction="OUTGOING", target='Device', edge_model='ConsistsOfDeviceEdge')
    has_accessory: list[Accessory] = ogm.Relation(relationship='HAS_ACCESSORY', direction="OUTGOING", target='Accessory', edge_model='HasAccessoryEdge')
    complies_with: list[Standard] = ogm.Relation(relationship='COMPLIES_WITH', direction="OUTGOING", target='Standard', edge_model='CompliesWithEdge')
    has_specification: list[Specification] = ogm.Relation(relationship='HAS_SPECIFICATION', direction="OUTGOING", target='Specification', edge_model='HasSpecificationEdge')
    has_indicator: list[Indicator] = ogm.Relation(relationship='HAS_INDICATOR', direction="OUTGOING", target='Indicator', edge_model='HasIndicatorEdge')
    has_interface: list[Interface] = ogm.Relation(relationship='HAS_INTERFACE', direction="OUTGOING", target='Interface', edge_model='HasInterfaceEdge')
    has_software: list[Software] = ogm.Relation(relationship='HAS_SOFTWARE', direction="OUTGOING", target='Software', edge_model='HasSoftwareEdge')
    causes_hazard: list[Hazard] = ogm.Relation(relationship='CAUSES_HAZARD', direction="OUTGOING", target='Hazard', edge_model='CausesHazardEdge')
    has_fault: list[Fault] = ogm.Relation(relationship='HAS_FAULT', direction="OUTGOING", target='Fault', edge_model='HasFaultEdge')


class Component(Thing, labels=['Entity', 'Component'], primary_label="Entity"):
    """A part that is built into a device, such as a housing, front screen, lens, laser diode or key.
    Accessory: a part that is added later. Indicator: a LED or display is always an Indicator."""

    has_specification: list[Specification] = ogm.Relation(relationship='HAS_SPECIFICATION', direction="OUTGOING", target='Specification', edge_model='HasSpecificationEdge')


class Accessory(Thing, labels=['Entity', 'Accessory'], primary_label="Entity"):
    """A part that is added to a device or used to mount, connect or operate it, such as a bracket, cable,
    distributor, external light, deflection mirror, reflector foil, memory card or screw. Component: a
    part that is already built into the device when it is delivered. Device: a unit that works on its
    own."""

    article_number: str | None = None
    type_code: str | None = None
    has_specification: list[Specification] = ogm.Relation(relationship='HAS_SPECIFICATION', direction="OUTGOING", target='Specification', edge_model='HasSpecificationEdge')
    has_fault: list[Fault] = ogm.Relation(relationship='HAS_FAULT', direction="OUTGOING", target='Fault', edge_model='HasFaultEdge')


class Standard(Thing, labels=['Entity', 'Standard'], primary_label="Entity"):
    """A published technical standard, EU directive or legal workplace regulation that a device is declared
    to meet or that applies to its use. Role: a person or organization with a responsibility; a Standard
    is a written rule and never a party."""


class Specification(Thing, labels=['Entity', 'Specification'], primary_label="Entity"):
    """A named technical value, setting or function of a device, such as supply voltage, protection class,
    response time, operating mode, parameter setting, averaging or safety function. Interface: the port,
    signal or data field itself. Standard: the written rule that a value refers to."""

    value: str | None = None
    condition: str | None = None
    complies_with: list[Standard] = ogm.Relation(relationship='COMPLIES_WITH', direction="OUTGOING", target='Standard', edge_model='CompliesWithEdge')


class Interface(Thing, labels=['Entity', 'Interface'], primary_label="Entity"):
    """A physical port, plug, terminal, input or output of a device, or a fieldbus, protocol, telegram or
    data field that it uses to exchange signals or data. Specification: an operating mode, a parameter
    or a value, even if it belongs to an interface."""

    terminal_designation: str | None = None
    pin_number: str | None = None
    signal: str | None = None
    function: str | None = None
    has_specification: list[Specification] = ogm.Relation(relationship='HAS_SPECIFICATION', direction="OUTGOING", target='Specification', edge_model='HasSpecificationEdge')


class Fault(Thing, labels=['Entity', 'Fault'], primary_label="Entity"):
    """An error state of a device, including its error status, that is reported with a fault code, has a
    cause and has a defined remedy or required reset. Indicator: the LED or display that shows the
    fault; a Fault is the error condition itself."""

    fault_or_malfunction: str | None = None
    possible_causes: str | None = None
    possible_measures: str | None = None
    led_state: str | None = None


class Indicator(Thing, labels=['Entity', 'Indicator'], primary_label="Entity"):
    """A LED, display or signal lamp on a device that shows its status or reports a fault to the user; it
    is an output for the user, not a part or port. Component: a mechanical or electronic part without a
    user display; Fault: the error state that the Indicator shows. A LED or display is always an
    Indicator, never a Component."""

    meaning: str | None = None
    led_state: str | None = None
    led_color: str | None = None
    signals_fault: list[Fault] = ogm.Relation(relationship='SIGNALS_FAULT', direction="OUTGOING", target='Fault', edge_model='SignalsFaultEdge')


class Hazard(Thing, labels=['Entity', 'Hazard'], primary_label="Entity"):
    """A danger that can injure people or damage property during use, installation or service, such as
    laser radiation or electric shock. A signal word such as GEFAHR or WARNUNG is not a thing.
    Procedure: the activity that creates the danger."""


class Role(Thing, labels=['Entity', 'Role'], primary_label="Entity"):
    """A group of people or an organization with a defined responsibility, such as operator, manufacturer
    or qualified electrician. Procedure: the task itself; a Role states who is allowed to carry it out."""

    is_authorized_to_perform: list[Procedure] = ogm.Relation(relationship='IS_AUTHORIZED_TO_PERFORM', direction="OUTGOING", target='Procedure', edge_model='IsAuthorizedToPerformEdge')


class Software(Thing, labels=['Entity', 'Software'], primary_label="Entity"):
    """A program, firmware, software module, configuration file or software license that runs on or
    configures a device; it is never physical hardware. Component: a physical part such as a housing; a
    Software module is code that runs on the device, e.g. a Generic Ethernet Module."""

    version: str | None = None


class Procedure(Thing, labels=['Entity', 'Procedure'], primary_label="Entity"):
    """A defined task, service or protective measure performed on a device, such as installation, testing,
    repair, grounding, a cybersecurity measure or a protection concept. Interface: a port, protocol or
    signal such as a byte handshake or the EDM contactor check; Hazard: the danger that may result from
    the task; Role: the person who is allowed to perform it; a Procedure is the action itself."""

    test_sequence: str | None = None
    resolves_fault: list[Fault] = ogm.Relation(relationship='RESOLVES_FAULT', direction="OUTGOING", target='Fault', edge_model='ResolvesFaultEdge')
    causes_hazard: list[Hazard] = ogm.Relation(relationship='CAUSES_HAZARD', direction="OUTGOING", target='Hazard', edge_model='CausesHazardEdge')
    performed_on: list[Thing] = ogm.Relation(relationship='PERFORMED_ON', direction="OUTGOING", target='Thing', edge_model='PerformedOnEdge')


THINGS = [Device, Component, Accessory, Standard, Specification, Interface, Fault, Indicator, Hazard, Role, Software, Procedure]
RELATIONS = [HasComponentEdge, ConsistsOfDeviceEdge, HasAccessoryEdge, CompliesWithEdge, HasSpecificationEdge, HasIndicatorEdge, SignalsFaultEdge, ResolvesFaultEdge, HasInterfaceEdge, HasSoftwareEdge, CausesHazardEdge, IsAuthorizedToPerformEdge, HasFaultEdge, PerformedOnEdge]
ALL = [*content.CONTENT, *THINGS, *RELATIONS]
