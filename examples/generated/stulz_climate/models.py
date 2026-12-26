# Generated from stulz-climate.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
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


class BelongsToSeriesEdge(content.Fact, type='BELONGS_TO_SERIES'):
    """Links a single device model to the product series it belongs to. Allowed: Device to DeviceSeries."""


class CompatibleWithEdge(content.Fact, type='COMPATIBLE_WITH'):
    """Shows that an indoor and an outdoor unit (or other devices) can be combined. Allowed: Device to
    Device; Device to DeviceSeries; DeviceSeries to DeviceSeries."""


class PartOfSystemEdge(content.Fact, type='PART_OF_SYSTEM'):
    """Places a device (Device) or a component within a larger system of devices, pipes and controls.
    Allowed: Device to System; Component to System."""


class HasValueEdge(content.Fact, type='HAS_VALUE'):
    """Assigns a named technical value, limit or interval with a number and unit to an item. Allowed:
    Device to NamedValue; DeviceSeries to NamedValue; Component to NamedValue; Accessory to NamedValue;
    Activity to NamedValue; Substance to NamedValue."""


class DisplaysErrorEdge(content.Fact, type='DISPLAYS_ERROR'):
    """Shows that a device signals a given error code or alarm. Allowed: Device to ErrorCode."""


class CausedByEdge(content.Fact, type='CAUSED_BY'):
    """Names the component whose fault or condition causes an error code. Allowed: ErrorCode to Component."""


class RemediesEdge(content.Fact, type='REMEDIES'):
    """States that an activity removes the cause of an error code. Allowed: Activity to ErrorCode."""


class ExtendsOrControlsEdge(content.Fact, type='EXTENDS_OR_CONTROLS'):
    """Describes that an accessory extends or controls a device or one of its components. Allowed:
    Accessory to Device; Accessory to DeviceSeries; Accessory to Component; Accessory to Accessory."""


class HasPartEdge(content.Fact, type='HAS_PART'):
    """Lists a component that belongs to the basic equipment of a device (Device), a device series
    (DeviceSeries) or another component, e.g. a terminal inside an electrical box. Allowed: Device to
    Component; DeviceSeries to Component; Component to Component."""


class MaintainsEdge(content.Fact, type='MAINTAINS'):
    """Links a maintenance or inspection activity to the component it services. Allowed: Activity to
    Component."""


class HasHazardEdge(content.Fact, type='HAS_HAZARD'):
    """Names a risk that arises from an activity (Activity), a substance (Substance) or a component
    (Component). Allowed: Activity to Hazard; Substance to Hazard; Component to Hazard."""


class MayPerformEdge(content.Fact, type='MAY_PERFORM'):
    """States that a person or qualification is allowed to carry out an activity. Allowed: Role to
    Activity."""


class IsSubjectToEdge(content.Fact, type='IS_SUBJECT_TO'):
    """Links a device or activity to the standard or regulation that applies to it. Allowed: Device to
    Standard; Activity to Standard."""


class UsesAccessoryEdge(content.Fact, type='USES_ACCESSORY'):
    """Links an activity to the tool or protective equipment (Accessory) that is needed to carry it out.
    Allowed: Activity to Accessory."""


class UsesSubstanceEdge(content.Fact, type='USES_SUBSTANCE'):
    """Links an activity or a component to a substance that is used, applied or handled with it, e.g.
    nitrogen for a pressure test or sealing compound on an installation plate. Allowed: Activity to
    Substance; Component to Substance."""


# Things


class Device(Thing, labels=['Entity', 'Device'], primary_label="Entity"):
    """Ein einzelnes, eigenständig betreibbares Klimagerät mit eigener Modellnummer, z. B. Innengerät,
    Außengerät, Wandgerät, Truhengerät oder Kaltwassersatz, einschließlich seiner Modellvariante sowie
    seiner Funktionen und Steuerungen wie Peak-Cut-Timer, Betriebsart, Jahreskühlfunktion,
    Frostschutzmanagement, Hochdruck-Management, I/U FUNCTION, I/U FAN oder FAN SPEED SET. Zubehör wie
    Fernbedienung oder App gehört zu Accessory; App Store und Google Play sind Plattformen; Batterien
    und Zündquellen sind keine Gerätefunktionen; Baureihen gehören zu DeviceSeries."""

    belongs_to_series: list[DeviceSeries] = ogm.Relation(relationship='BELONGS_TO_SERIES', direction="OUTGOING", target='DeviceSeries', edge_model='BelongsToSeriesEdge')
    compatible_with: list[Thing] = ogm.Relation(relationship='COMPATIBLE_WITH', direction="OUTGOING", target='Thing', edge_model='CompatibleWithEdge')
    part_of_system: list[System] = ogm.Relation(relationship='PART_OF_SYSTEM', direction="OUTGOING", target='System', edge_model='PartOfSystemEdge')
    has_value: list[NamedValue] = ogm.Relation(relationship='HAS_VALUE', direction="OUTGOING", target='NamedValue', edge_model='HasValueEdge')
    displays_error: list[ErrorCode] = ogm.Relation(relationship='DISPLAYS_ERROR', direction="OUTGOING", target='ErrorCode', edge_model='DisplaysErrorEdge')
    has_part: list[Component] = ogm.Relation(relationship='HAS_PART', direction="OUTGOING", target='Component', edge_model='HasPartEdge')
    is_subject_to: list[Standard] = ogm.Relation(relationship='IS_SUBJECT_TO', direction="OUTGOING", target='Standard', edge_model='IsSubjectToEdge')


class DeviceSeries(Thing, labels=['Entity', 'DeviceSeries'], primary_label="Entity"):
    """Produktfamilie aus mehreren Geräten gleicher Bauart, die unter einem Reihennamen mit einem
    Modellbereich zusammengefasst ist, z. B. SRK15–50ZTL-W; sie wird nie allein als ein Gerät betrieben.
    Ein einzelnes Modell mit eigener Modellnummer ist Device; die Baureihe ist die Familie, zu der
    mehrere solche Modelle gehören."""

    compatible_with: list[DeviceSeries] = ogm.Relation(relationship='COMPATIBLE_WITH', direction="OUTGOING", target='DeviceSeries', edge_model='CompatibleWithEdge')
    has_value: list[NamedValue] = ogm.Relation(relationship='HAS_VALUE', direction="OUTGOING", target='NamedValue', edge_model='HasValueEdge')
    has_part: list[Component] = ogm.Relation(relationship='HAS_PART', direction="OUTGOING", target='Component', edge_model='HasPartEdge')


class ErrorCode(Thing, labels=['Entity', 'ErrorCode'], primary_label="Entity"):
    """Störung, Alarm, Defekt oder Signalton am Gerät mit Kennung, Ursache (z. B. Undichtheit,
    Verschmutzung, Korrosion, Verschleiß, Alterung) und Abhilfe. Hazard ist das Risiko für Personen oder
    Umwelt, Substance ist der Stoff selbst; ErrorCode ist nur die Anzeige einer Störung am Gerät mit
    ihrer Ursache und Abhilfe."""

    error_code: str | None = None
    alarm_description: str | None = None
    cause: str | None = None
    remedy: str | None = None
    caused_by: list[Component] = ogm.Relation(relationship='CAUSED_BY', direction="OUTGOING", target='Component', edge_model='CausedByEdge')


class Accessory(Thing, labels=['Entity', 'Accessory'], primary_label="Entity"):
    """Optional bestelltes oder mitgeliefertes Zusatzteil oder Bedienmittel, das ein Gerät ergänzt oder
    steuert, z. B. Fernbedienung, Adapter, WLAN-Router, Präsenzmelder oder App, sowie Werkzeug und
    Schutzausrüstung für die Arbeit. Component ist ein Teil der Grundausstattung oder Installation, das
    fest verbaut bleibt (z. B. Kondensatschlauch, Kabelbinder); Device ist ein eigenständig betreibbares
    Gerät mit Modellnummer und kein Zubehör."""

    item_number: str | None = None
    explanation: str | None = None
    size: str | None = None
    has_value: list[NamedValue] = ogm.Relation(relationship='HAS_VALUE', direction="OUTGOING", target='NamedValue', edge_model='HasValueEdge')
    extends_or_controls: list[Thing] = ogm.Relation(relationship='EXTENDS_OR_CONTROLS', direction="OUTGOING", target='Thing', edge_model='ExtendsOrControlsEdge')


class Component(Thing, labels=['Entity', 'Component'], primary_label="Entity"):
    """Teil der Grundausstattung oder der Installation, das zum Gerät gehört und dauerhaft verbaut ist oder
    getauscht werden kann, z. B. Filter, Kondensatschlauch, Leitungsummantelung, Kabelbinder,
    Unterlegscheibe, Rohrleitungsdurchführung oder Typenschild. Accessory ist ein optionales Zusatzteil,
    Werkzeug oder Schutzausrüstung, das nicht zur Grundausstattung gehört; Substance ist ein Stoff wie
    Kältemittel oder Kupfer, kein Bauteil."""

    function: str | None = None
    explanation: str | None = None
    maintenance_interval_half_yearly: bool | None = None
    maintenance_interval_yearly: bool | None = None
    maintenance_interval_every_5_years: bool | None = None
    dimension: str | None = None
    part_of_system: list[System] = ogm.Relation(relationship='PART_OF_SYSTEM', direction="OUTGOING", target='System', edge_model='PartOfSystemEdge')
    has_value: list[NamedValue] = ogm.Relation(relationship='HAS_VALUE', direction="OUTGOING", target='NamedValue', edge_model='HasValueEdge')
    has_part: list[Component] = ogm.Relation(relationship='HAS_PART', direction="OUTGOING", target='Component', edge_model='HasPartEdge')
    has_hazard: list[Hazard] = ogm.Relation(relationship='HAS_HAZARD', direction="OUTGOING", target='Hazard', edge_model='HasHazardEdge')
    uses_substance: list[Substance] = ogm.Relation(relationship='USES_SUBSTANCE', direction="OUTGOING", target='Substance', edge_model='UsesSubstanceEdge')


class Activity(Thing, labels=['Entity', 'Activity'], primary_label="Entity"):
    """Eine Arbeit, ein Vorgang oder ein Messaufbau am Gerät oder an einer Anlage, etwa Montage, Bohrung,
    Wartung, Inspektion, Prüfung, Dichtheitsprüfung, Messung oder Kondensatableitung. Hazard ist das
    Risiko, das bei der Tätigkeit entsteht; Activity ist die Arbeit selbst."""

    has_value: list[NamedValue] = ogm.Relation(relationship='HAS_VALUE', direction="OUTGOING", target='NamedValue', edge_model='HasValueEdge')
    remedies: list[ErrorCode] = ogm.Relation(relationship='REMEDIES', direction="OUTGOING", target='ErrorCode', edge_model='RemediesEdge')
    maintains: list[Component] = ogm.Relation(relationship='MAINTAINS', direction="OUTGOING", target='Component', edge_model='MaintainsEdge')
    has_hazard: list[Hazard] = ogm.Relation(relationship='HAS_HAZARD', direction="OUTGOING", target='Hazard', edge_model='HasHazardEdge')
    is_subject_to: list[Standard] = ogm.Relation(relationship='IS_SUBJECT_TO', direction="OUTGOING", target='Standard', edge_model='IsSubjectToEdge')
    uses_accessory: list[Accessory] = ogm.Relation(relationship='USES_ACCESSORY', direction="OUTGOING", target='Accessory', edge_model='UsesAccessoryEdge')
    uses_substance: list[Substance] = ogm.Relation(relationship='USES_SUBSTANCE', direction="OUTGOING", target='Substance', edge_model='UsesSubstanceEdge')


class Hazard(Thing, labels=['Entity', 'Hazard'], primary_label="Entity"):
    """Ein Risiko für Personen, Sachen oder Umwelt, das bei einer Tätigkeit oder am Gerät entstehen kann,
    z. B. Stromschlag, Verbrennung, Vergiftung, Brand oder Quetschung, einschließlich seines Signalworts
    (GEFAHR, WARNUNG, VORSICHT) und Warnzeichen wie dem Dreiecksymbol. Substance ist der Stoff selbst,
    z. B. Ölnebel oder brennbares Gas; Hazard ist nur das Risiko, das davon ausgeht, etwa Vergiftung
    oder Brand. ErrorCode ist eine Störungsanzeige am Gerät."""

    meaning: str | None = None
    signal_word: str | None = None
    consequence_if_ignored: str | None = None


class Role(Thing, labels=['Entity', 'Role'], primary_label="Entity"):
    """Person, Personengruppe, Funktion oder Qualifikation, die bestimmte Tätigkeiten ausführen oder
    verantworten darf oder besonders zu schützen ist, z. B. Fachpersonal, Kältefachkraft, Sachkunde,
    Fachbetriebseignung, Personal oder Kinder. Standard regelt die Anforderungen an eine Tätigkeit; Role
    beschreibt nur, wer sie ausführen oder verantworten darf oder wer gefährdet ist. Schutzausrüstung
    gehört zu Accessory."""

    may_perform: list[Activity] = ogm.Relation(relationship='MAY_PERFORM', direction="OUTGOING", target='Activity', edge_model='MayPerformEdge')


class Standard(Thing, labels=['Entity', 'Standard'], primary_label="Entity"):
    """Eine verbindliche oder empfohlene Regel, die für ein Gerät oder eine Tätigkeit gilt, etwa eine
    ISO-Norm, eine EU-Richtlinie oder ein nationales Gesetz. OperatingLimit ist eine technische Vorgabe
    des Geräts oder seiner Aufstellung, z. B. eine Temperaturgrenze; Standard ist die externe Regel
    selbst."""


class Substance(Thing, labels=['Entity', 'Substance'], primary_label="Entity"):
    """Ein Stoff oder Werkstoff, der im Gerät oder bei einer Tätigkeit vorkommt, z. B. Kältemittel,
    Kältemittelöl, Ölnebel, brennbares Gas, toxisches Gas, Kondensat, Glykol oder Kupfer. Hazard ist das
    Risiko, das von einem Stoff ausgeht, z. B. Vergiftung oder Brand; Component ist ein Bauteil wie die
    Leitungsummantelung, kein Stoff."""

    glycol_share: float | None = None  # '%'
    freezing_limit_temperature: float | None = None  # '°C'
    has_value: list[NamedValue] = ogm.Relation(relationship='HAS_VALUE', direction="OUTGOING", target='NamedValue', edge_model='HasValueEdge')
    has_hazard: list[Hazard] = ogm.Relation(relationship='HAS_HAZARD', direction="OUTGOING", target='Hazard', edge_model='HasHazardEdge')


class System(Thing, labels=['Entity', 'System'], primary_label="Entity"):
    """Anlage aus mehreren Geräten, Leitungen und Steuerungen, etwa ein Kältekreislauf,
    Kaltwasserkreislauf, Kondensatsystem, Bussystem wie Fernbedienungsbus oder IO-Bus,
    Gebäudeleittechnik (GLT) oder Schaltanlage, in der Innen- und Außengerät zusammenarbeiten. Device
    ist ein einzelnes Gerät mit Modellnummer; System ist die Gesamtanlage aus mehreren Geräten und
    Kreisläufen."""


class NamedValue(Thing, labels=['Entity', 'NamedValue'], primary_label="Entity"):
    """Ein benannter Kennwert, eine Einsatzgrenze oder eine Einstellung mit Zahl und Einheit, z. B.
    Kühlleistung 3,5 kW, max. Leitungslänge 20 m, Mindestabstand 1 m, Überhitzung 5 K oder eine Frist
    wie 8 Stunden. Der Name sagt, was gemessen wird. Das Gerät oder das Bauteil, zu dem der Wert gehört,
    und ein Text ohne Zahl."""

    value: str | None = None
    condition: str | None = None


THINGS = [Device, DeviceSeries, ErrorCode, Accessory, Component, Activity, Hazard, Role, Standard, Substance, System, NamedValue]
RELATIONS = [BelongsToSeriesEdge, CompatibleWithEdge, PartOfSystemEdge, HasValueEdge, DisplaysErrorEdge, CausedByEdge, RemediesEdge, ExtendsOrControlsEdge, HasPartEdge, MaintainsEdge, HasHazardEdge, MayPerformEdge, IsSubjectToEdge, UsesAccessoryEdge, UsesSubstanceEdge]
ALL = [*content.CONTENT, *THINGS, *RELATIONS]
