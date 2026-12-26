# Generated from stulz-climate.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""What the small model reads and what it may answer."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

ThingType = Literal[
    'Device',
    'DeviceSeries',
    'ErrorCode',
    'Accessory',
    'Component',
    'Activity',
    'Hazard',
    'Role',
    'Standard',
    'Substance',
    'System',
    'NamedValue',
    'Other',
]
RelationType = Literal[
    'BELONGS_TO_SERIES',
    'COMPATIBLE_WITH',
    'PART_OF_SYSTEM',
    'HAS_VALUE',
    'DISPLAYS_ERROR',
    'CAUSED_BY',
    'REMEDIES',
    'EXTENDS_OR_CONTROLS',
    'HAS_PART',
    'MAINTAINS',
    'HAS_HAZARD',
    'MAY_PERFORM',
    'IS_SUBJECT_TO',
    'USES_ACCESSORY',
    'USES_SUBSTANCE',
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
    '- Device: Ein einzelnes, eigenständig betreibbares Klimagerät mit eigener Modellnummer, z. B. Innengerät, Außengerät, Wandgerät, Truhengerät oder Kaltwassersatz, einschließlich seiner Modellvariante sowie seiner Funktionen und Steuerungen wie Peak-Cut-Timer, Betriebsart, Jahreskühlfunktion, Frostschutzmanagement, Hochdruck-Management, I/U FUNCTION, I/U FAN oder FAN SPEED SET. Zubehör wie Fernbedienung oder App gehört zu Accessory; App Store und Google Play sind Plattformen; Batterien und Zündquellen sind keine Gerätefunktionen; Baureihen gehören zu DeviceSeries. Example: SRC35ZS-W.\n'
    '- DeviceSeries: Produktfamilie aus mehreren Geräten gleicher Bauart, die unter einem Reihennamen mit einem Modellbereich zusammengefasst ist, z. B. SRK15–50ZTL-W; sie wird nie allein als ein Gerät betrieben. Ein einzelnes Modell mit eigener Modellnummer ist Device; die Baureihe ist die Familie, zu der mehrere solche Modelle gehören. Example: FDK-Baureihe.\n'
    '- ErrorCode: Störung, Alarm, Defekt oder Signalton am Gerät mit Kennung, Ursache (z. B. Undichtheit, Verschmutzung, Korrosion, Verschleiß, Alterung) und Abhilfe. Hazard ist das Risiko für Personen oder Umwelt, Substance ist der Stoff selbst; ErrorCode ist nur die Anzeige einer Störung am Gerät mit ihrer Ursache und Abhilfe. Example: E9 Abtaufehler.\n'
    '- Accessory: Optional bestelltes oder mitgeliefertes Zusatzteil oder Bedienmittel, das ein Gerät ergänzt oder steuert, z. B. Fernbedienung, Adapter, WLAN-Router, Präsenzmelder oder App, sowie Werkzeug und Schutzausrüstung für die Arbeit. Component ist ein Teil der Grundausstattung oder Installation, das fest verbaut bleibt (z. B. Kondensatschlauch, Kabelbinder); Device ist ein eigenständig betreibbares Gerät mit Modellnummer und kein Zubehör. Example: Schutzbrille.\n'
    '- Component: Teil der Grundausstattung oder der Installation, das zum Gerät gehört und dauerhaft verbaut ist oder getauscht werden kann, z. B. Filter, Kondensatschlauch, Leitungsummantelung, Kabelbinder, Unterlegscheibe, Rohrleitungsdurchführung oder Typenschild. Accessory ist ein optionales Zusatzteil, Werkzeug oder Schutzausrüstung, das nicht zur Grundausstattung gehört; Substance ist ein Stoff wie Kältemittel oder Kupfer, kein Bauteil. Example: Kältemittelleitung.\n'
    '- Activity: Eine Arbeit, ein Vorgang oder ein Messaufbau am Gerät oder an einer Anlage, etwa Montage, Bohrung, Wartung, Inspektion, Prüfung, Dichtheitsprüfung, Messung oder Kondensatableitung. Hazard ist das Risiko, das bei der Tätigkeit entsteht; Activity ist die Arbeit selbst. Example: Vakuumierung.\n'
    '- Hazard: Ein Risiko für Personen, Sachen oder Umwelt, das bei einer Tätigkeit oder am Gerät entstehen kann, z. B. Stromschlag, Verbrennung, Vergiftung, Brand oder Quetschung, einschließlich seines Signalworts (GEFAHR, WARNUNG, VORSICHT) und Warnzeichen wie dem Dreiecksymbol. Substance ist der Stoff selbst, z. B. Ölnebel oder brennbares Gas; Hazard ist nur das Risiko, das davon ausgeht, etwa Vergiftung oder Brand. ErrorCode ist eine Störungsanzeige am Gerät. Example: Erfrierung.\n'
    '- Role: Person, Personengruppe, Funktion oder Qualifikation, die bestimmte Tätigkeiten ausführen oder verantworten darf oder besonders zu schützen ist, z. B. Fachpersonal, Kältefachkraft, Sachkunde, Fachbetriebseignung, Personal oder Kinder. Standard regelt die Anforderungen an eine Tätigkeit; Role beschreibt nur, wer sie ausführen oder verantworten darf oder wer gefährdet ist. Schutzausrüstung gehört zu Accessory. Example: Elektrofachkraft.\n'
    '- Standard: Eine verbindliche oder empfohlene Regel, die für ein Gerät oder eine Tätigkeit gilt, etwa eine ISO-Norm, eine EU-Richtlinie oder ein nationales Gesetz. OperatingLimit ist eine technische Vorgabe des Geräts oder seiner Aufstellung, z. B. eine Temperaturgrenze; Standard ist die externe Regel selbst. Example: DIN EN 378.\n'
    '- Substance: Ein Stoff oder Werkstoff, der im Gerät oder bei einer Tätigkeit vorkommt, z. B. Kältemittel, Kältemittelöl, Ölnebel, brennbares Gas, toxisches Gas, Kondensat, Glykol oder Kupfer. Hazard ist das Risiko, das von einem Stoff ausgeht, z. B. Vergiftung oder Brand; Component ist ein Bauteil wie die Leitungsummantelung, kein Stoff. Example: R32.\n'
    '- System: Anlage aus mehreren Geräten, Leitungen und Steuerungen, etwa ein Kältekreislauf, Kaltwasserkreislauf, Kondensatsystem, Bussystem wie Fernbedienungsbus oder IO-Bus, Gebäudeleittechnik (GLT) oder Schaltanlage, in der Innen- und Außengerät zusammenarbeiten. Device ist ein einzelnes Gerät mit Modellnummer; System ist die Gesamtanlage aus mehreren Geräten und Kreisläufen. Example: Multisplitanlage.\n'
    '- NamedValue: Ein benannter Kennwert, eine Einsatzgrenze oder eine Einstellung mit Zahl und Einheit, z. B. Kühlleistung 3,5 kW, max. Leitungslänge 20 m, Mindestabstand 1 m, Überhitzung 5 K oder eine Frist wie 8 Stunden. Der Name sagt, was gemessen wird. Das Gerät oder das Bauteil, zu dem der Wert gehört, und ein Text ohne Zahl. Example: Kühlleistung.\n'
    '- Other: use this when no type fits.\n'
    '\n'
    'Allowed relations (source -> target). Use no others:\n'
    '- BELONGS_TO_SERIES: Device -> DeviceSeries. Links a single device model to the product series it belongs to.\n'
    '- COMPATIBLE_WITH: Device -> Device; Device -> DeviceSeries; DeviceSeries -> DeviceSeries. Shows that an indoor and an outdoor unit (or other devices) can be combined.\n'
    '- PART_OF_SYSTEM: Device -> System; Component -> System. Places a device (Device) or a component within a larger system of devices, pipes and controls.\n'
    '- HAS_VALUE: Device -> NamedValue; DeviceSeries -> NamedValue; Component -> NamedValue; Accessory -> NamedValue; Activity -> NamedValue; Substance -> NamedValue. Assigns a named technical value, limit or interval with a number and unit to an item.\n'
    '- DISPLAYS_ERROR: Device -> ErrorCode. Shows that a device signals a given error code or alarm.\n'
    '- CAUSED_BY: ErrorCode -> Component. Names the component whose fault or condition causes an error code.\n'
    '- REMEDIES: Activity -> ErrorCode. States that an activity removes the cause of an error code.\n'
    '- EXTENDS_OR_CONTROLS: Accessory -> Device; Accessory -> DeviceSeries; Accessory -> Component; Accessory -> Accessory. Describes that an accessory extends or controls a device or one of its components.\n'
    '- HAS_PART: Device -> Component; DeviceSeries -> Component; Component -> Component. Lists a component that belongs to the basic equipment of a device (Device), a device series (DeviceSeries) or another component, e.g. a terminal inside an electrical box.\n'
    '- MAINTAINS: Activity -> Component. Links a maintenance or inspection activity to the component it services.\n'
    '- HAS_HAZARD: Activity -> Hazard; Substance -> Hazard; Component -> Hazard. Names a risk that arises from an activity (Activity), a substance (Substance) or a component (Component).\n'
    '- MAY_PERFORM: Role -> Activity. States that a person or qualification is allowed to carry out an activity.\n'
    '- IS_SUBJECT_TO: Device -> Standard; Activity -> Standard. Links a device or activity to the standard or regulation that applies to it.\n'
    '- USES_ACCESSORY: Activity -> Accessory. Links an activity to the tool or protective equipment (Accessory) that is needed to carry it out.\n'
    '- USES_SUBSTANCE: Activity -> Substance; Component -> Substance. Links an activity or a component to a substance that is used, applied or handled with it, e.g. nitrogen for a pressure test or sealing compound on an installation plate.\n'
    '\n'
    'These are attributes, never entities: ErrorCode.error_code, ErrorCode.alarm_description, ErrorCode.cause, ErrorCode.remedy, Accessory.item_number, Accessory.explanation, Accessory.size, Component.function, Component.explanation, Component.maintenance_interval_half_yearly, Component.maintenance_interval_yearly, Component.maintenance_interval_every_5_years, Component.dimension, Hazard.meaning, Hazard.signal_word, Hazard.consequence_if_ignored, Substance.glycol_share [%], Substance.freezing_limit_temperature [°C], NamedValue.value, NamedValue.condition\n'
)
