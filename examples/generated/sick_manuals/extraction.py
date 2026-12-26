# Generated from sick-manuals.ontology.yaml, version 0.5.0. Do not edit. Run the generator again after a change of the ontology.
"""What the small model reads and what it may answer."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

ThingType = Literal[
    'Device',
    'Component',
    'Accessory',
    'Standard',
    'Specification',
    'Interface',
    'Fault',
    'Indicator',
    'Hazard',
    'Role',
    'Software',
    'Procedure',
    'Other',
]
RelationType = Literal[
    'HAS_COMPONENT',
    'CONSISTS_OF_DEVICE',
    'HAS_ACCESSORY',
    'COMPLIES_WITH',
    'HAS_SPECIFICATION',
    'HAS_INDICATOR',
    'SIGNALS_FAULT',
    'RESOLVES_FAULT',
    'HAS_INTERFACE',
    'HAS_SOFTWARE',
    'CAUSES_HAZARD',
    'IS_AUTHORIZED_TO_PERFORM',
    'HAS_FAULT',
    'PERFORMED_ON',
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FoundThing(Strict):
    name: str
    type: ThingType
    value: str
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
    '- Device: A product, machine, controller or complete safety system that is installed as one unit, from SICK or another maker, such as a sensor, a sensor pair, a camera, a safety controller or a PLC. Accessory: a part that is added to a device, such as a bracket or an external light. Component: a part built into a device. Example: Lichtgitter.\n'
    '- Component: A part that is built into a device, such as a housing, front screen, lens, laser diode or key. Accessory: a part that is added later. Indicator: a LED or display is always an Indicator. Example: Kühlkörper.\n'
    '- Accessory: A part that is added to a device or used to mount, connect or operate it, such as a bracket, cable, distributor, external light, deflection mirror, reflector foil, memory card or screw. Component: a part that is already built into the device when it is delivered. Device: a unit that works on its own. Example: Schutzscheibe.\n'
    '- Standard: A published technical standard, EU directive or legal workplace regulation that a device is declared to meet or that applies to its use. Role: a person or organization with a responsibility; a Standard is a written rule and never a party. Example: EN 62061.\n'
    '- Specification: A named technical value, setting or function of a device, such as supply voltage, protection class, response time, operating mode, parameter setting, averaging or safety function. Interface: the port, signal or data field itself. Standard: the written rule that a value refers to. Example: Betriebstemperatur.\n'
    '- Interface: A physical port, plug, terminal, input or output of a device, or a fieldbus, protocol, telegram or data field that it uses to exchange signals or data. Specification: an operating mode, a parameter or a value, even if it belongs to an interface. Example: USB-Anschluss.\n'
    '- Fault: An error state of a device, including its error status, that is reported with a fault code, has a cause and has a defined remedy or required reset. Indicator: the LED or display that shows the fault; a Fault is the error condition itself. Example: Drahtbruch.\n'
    '- Indicator: A LED, display or signal lamp on a device that shows its status or reports a fault to the user; it is an output for the user, not a part or port. Component: a mechanical or electronic part without a user display; Fault: the error state that the Indicator shows. A LED or display is always an Indicator, never a Component. Example: Blinkcode der Statusanzeige.\n'
    '- Hazard: A danger that can injure people or damage property during use, installation or service, such as laser radiation or electric shock. A signal word such as GEFAHR or WARNUNG is not a thing. Procedure: the activity that creates the danger. Example: Quetschgefahr.\n'
    '- Role: A group of people or an organization with a defined responsibility, such as operator, manufacturer or qualified electrician. Procedure: the task itself; a Role states who is allowed to carry it out. Example: Servicetechniker.\n'
    '- Software: A program, firmware, software module, configuration file or software license that runs on or configures a device; it is never physical hardware. Component: a physical part such as a housing; a Software module is code that runs on the device, e.g. a Generic Ethernet Module. Example: Parametriersoftware.\n'
    '- Procedure: A defined task, service or protective measure performed on a device, such as installation, testing, repair, grounding, a cybersecurity measure or a protection concept. Interface: a port, protocol or signal such as a byte handshake or the EDM contactor check; Hazard: the danger that may result from the task; Role: the person who is allowed to perform it; a Procedure is the action itself. Example: Sichtprüfung.\n'
    '- Other: use this when no type fits.\n'
    '\n'
    'Allowed relations (source -> target). Use no others:\n'
    '- HAS_COMPONENT: Device -> Component. A device contains a built-in part that has no article number of its own.\n'
    '- CONSISTS_OF_DEVICE: Device -> Device. A safety system or complete unit is composed of separately orderable devices.\n'
    '- HAS_ACCESSORY: Device -> Accessory. A device can be extended or mounted with a separately sold accessory.\n'
    '- COMPLIES_WITH: Device -> Standard; Specification -> Standard. A device meets a published standard or directive, or the value of a specification is stated according to it.\n'
    '- HAS_SPECIFICATION: Device -> Specification; Accessory -> Specification; Interface -> Specification; Component -> Specification. A thing has a named technical value or setting, such as supply voltage or protection class.\n'
    '- HAS_INDICATOR: Device -> Indicator. A device has an LED or display that shows its status to the user.\n'
    '- SIGNALS_FAULT: Indicator -> Fault. An indicator lights up or displays an error state of the device.\n'
    '- RESOLVES_FAULT: Procedure -> Fault. A defined procedure removes the cause of a fault or performs the required reset.\n'
    '- HAS_INTERFACE: Device -> Interface. A device exposes a physical port, signal input or protocol for exchanging data or signals.\n'
    '- HAS_SOFTWARE: Device -> Software. A device runs or is configured by a firmware, software module or license.\n'
    '- CAUSES_HAZARD: Procedure -> Hazard; Device -> Hazard. A task performed on a device can create a danger for people.\n'
    '- IS_AUTHORIZED_TO_PERFORM: Role -> Procedure. A role is permitted to carry out a given task on a device.\n'
    '- HAS_FAULT: Device -> Fault; Accessory -> Fault. The fault can occur on this device.\n'
    '- PERFORMED_ON: Procedure -> Device; Procedure -> Accessory. The task is carried out on this device or accessory.\n'
    '\n'
    'These are attributes, never entities: Device.article_number, Device.type_code, Accessory.article_number, Accessory.type_code, Specification.value, Specification.condition, Interface.terminal_designation, Interface.pin_number, Interface.signal, Interface.function, Fault.fault_or_malfunction, Fault.possible_causes, Fault.possible_measures, Fault.led_state, Indicator.meaning, Indicator.led_state, Indicator.led_color, Software.version, Procedure.test_sequence\n'
)
