# Generated from majorel-policies.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""What the small model reads and what it may answer."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

ThingType = Literal[
    'Company',
    'Department',
    'Employee',
    'Location',
    'Policy',
    'Law',
    'Process',
    'System',
    'Benefit',
    'Limit',
    'Risk',
    'ServiceProvider',
    'Prohibition',
    'Other',
]
RelationType = Literal[
    'APPLIES_TO',
    'IS_RESPONSIBLE_FOR',
    'APPROVES',
    'LIMITED_BY',
    'COVERS_COSTS',
    'RECEIVES',
    'PERFORMS',
    'HAS_STEP',
    'USES',
    'FORWARDED_TO',
    'REFERS_TO',
    'PROHIBITS',
    'PREVENTS',
    'CONSULTS',
    'CONTACTS',
    'VALID_IN',
    'GRANTS',
    'PROVIDED_BY',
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
    '- Company: Eine rechtlich selbständige Gesellschaft mit eigener Rechtsform, etwa Arbeitgeber oder Konzerngesellschaft, für die eine Regel gilt oder die einen Vorgang trägt. Department für Abteilungen, Betriebe oder Bereiche ohne eigene Rechtsform, z. B. Personalabteilung oder ZFV; eine Gesellschaft mit eigener Rechtsform bleibt Company. Example: Bertelsmann SE & Co. KGaA.\n'
    '- Department: Eine organisatorische Einheit ohne eigene Rechtsform, etwa Abteilung, Sekretariat, Betrieb, Geschäftsführung, Team oder Gremium, die Aufgaben, Genehmigungen oder Prozessschritte verantwortet. Employee für eine einzelne Person oder Personengruppe in ihrer Rolle; Company für eine Gesellschaft mit eigener Rechtsform. Eine Einheit wie Corporate HR oder Geschäftsführung bleibt Department, auch wenn Personen für sie handeln. Example: Rechnungswesen.\n'
    '- Employee: Eine Rolle oder Gruppe von Menschen, etwa Mitarbeitende, Vorgesetzte, Entsandte oder mitreisende Familienangehörige. Der Name einer einzelnen Person ist kein Ding, er gehört zu Other; Department für Einheiten wie Personalabteilung, Management oder Geschäftsführung, auch wenn Personen sie vertreten. Example: Auszubildende.\n'
    '- Location: Ein Land, Ort oder Arbeitsort, in dem eine Regel gilt oder ein Vorgang stattfindet, etwa Heimat- oder Gastland, Homeoffice oder auswärtige Tätigkeitsstätte. Company für den Arbeitgeber mit Rechtsform; Location ist ein geografischer oder tätigkeitsbezogener Ort. Example: Frankreich.\n'
    '- Policy: Eine vom Unternehmen selbst gesetzte verbindliche Regel, etwa Richtlinie, Betriebsvereinbarung, Datenschutzrichtlinie, Nutzungsbedingungen oder ein Grundsatz wie Vier-Augen-Prinzip, die festlegt, für wen und wo sie gilt und welche Pflichten, Verbote, Ziele, Ausnahmen, Ausschlüsse oder Sanktionen sie enthält. Law für Normen von außen oder vereinbarte Verträge wie Gesetz, Tarifvertrag, Einzelvertrag oder Rahmenvertrag, auch wenn eine interne Regel auf sie verweist; Process für Abläufe mit festen Schritten. Example: Sicherheitsrichtlinie.\n'
    '- Law: Eine von außen gesetzte oder mit Dritten vereinbarte verbindliche Norm, etwa Gesetz, Verordnung, ausländische Vorschrift, Tarifvertrag, Rahmen- oder Einzelvertrag, Arbeitsvertrag, Rechtsgebiete wie Immigration, Sozialversicherung oder Steuern sowie steuerliche Regeln wie Vorsteuerabzug. Policy für Regeln, die das Unternehmen selbst setzt, auch wenn sie Gesetze umsetzen; Benefit für die Leistung, die der Mitarbeiter daraus erhält. Example: Mutterschutzgesetz.\n'
    '- Process: Ein Ablauf mit mehreren Schritten, die nacheinander von bestimmten Personen oder Stellen ausgeführt werden, etwa Dienstreise, Entsendung (Lang- oder Kurzzeit), Versetzung, Reisekostenabrechnung oder Genehmigungsverfahren; ein einzelner Antrag, der ihn durchläuft, ist ein Vorgang dieses Ablaufs. System für das Werkzeug, Formular oder den Kanal, über den der Ablauf läuft, auch wenn er ein Portal nutzt; Policy für Grundsätze ohne feste Schrittfolge wie Vier-Augen-Prinzip. Example: Onboarding.\n'
    '- System: Ein Mittel oder Datenbestand, über den bzw. in dem ein Vorgang erfasst, eingereicht, gespeichert oder gemeldet wird, etwa IT-Anwendung, Kanal wie Telefon oder Teams, Formular, Nachweis wie eine Aufenthaltserlaubnis, Protokoll oder Datensatz wie Bankstammdaten. Process für die Abfolge der Schritte mit Zuständigen, z. B. die Reisekostenabrechnung; organisatorische Einheiten wie HR gehören zu Department. Example: Zeiterfassungs-App.\n'
    '- Benefit: Eine Leistung, ein Vorteil, eine Zahlung, Sachleistung oder Maßnahme, die das Unternehmen dem Mitarbeiter gewährt, etwa Reisekosten, Unterkunft, Mietwagen, Arbeitsmittel, Weiterbildung wie Gruppen- oder Einzelunterricht, flexible Arbeitsmodelle oder Einmalzahlung. Law für gesetzliche Ansprüche und steuerliche Regeln wie Vorsteuererstattung, doppelte Haushaltsführung oder gesetzliche Rentenversicherung; ServiceProvider ist der Träger; Limit ist nur der Betrag oder die Frist. Example: Jobticket.\n'
    '- Limit: Ein Betrag, Höchstsatz, eine Frist, nachgewiesene Höhe oder eine Voraussetzung wie Ausbildung, betriebliche Notwendigkeit oder Einreiseanforderung, die unter einer genannten Bedingung gilt. Benefit für die Leistung selbst, die der Mitarbeiter erhält; Limit ist nur die Zahl, Frist oder Bedingung dazu. Example: maximal 90 Tage.\n'
    '- Risk: Eine Gefahr oder ein möglicher Schaden, den eine Regel oder ein Verbot verhindern soll. Policy für die Regel selbst, die verbietet oder vorschreibt; Prohibition für das verbotene Verhalten selbst wie Belästigung; Risk ist die Gefahr, gegen die sich eine Regel richtet. Example: Betrug.\n'
    '- ServiceProvider: Eine externe Organisation, Behörde oder ein Geschäftspartner, der eine Leistung erbringt, finanziert, beauftragt oder als Auftraggeber bzw. Vertragspartner auftritt, etwa Reisebüro, Umzugsunternehmen, Sozialversicherungsträger, Familienkasse oder Auswärtiges Amt. Company für die eigene Gesellschaft, für die die Regel gilt; ServiceProvider ist ein fremder Erbringer, Träger oder Partner, die Leistung selbst gehört zu Benefit. Example: Versicherungsmakler.\n'
    '- Prohibition: Etwas, das eine Regel verbietet, ausschließt oder nicht bezahlt, etwa ein verbotenes Verhalten wie Bestechung, ein verbotener Gegenstand oder nicht erstattete Kosten. Risk für die Gefahr oder den Schaden, den eine Regel verhindern soll; Benefit für Leistungen, die gewährt werden; Policy für die Regel selbst. Example: Bestechung.\n'
    '- Other: use this when no type fits.\n'
    '\n'
    'Allowed relations (source -> target). Use no others:\n'
    '- APPLIES_TO: Policy -> Employee; Policy -> Location; Policy -> Company; Law -> Employee; Policy -> Department. Eine Richtlinie gilt für eine Person, Personengruppe, einen Ort oder eine organisatorische Einheit (Department) wie Betrieb oder Abteilung.\n'
    '- IS_RESPONSIBLE_FOR: Department -> Policy; Employee -> Policy. Eine Abteilung oder Person trägt die Verantwortung für eine Richtlinie.\n'
    '- APPROVES: Department -> Benefit; Department -> Process; Employee -> Process; Employee -> Benefit. Eine Person genehmigt eine Leistung, etwa eine Business Class Reise durch das zuständige GL-Mitglied. Für Abteilungen gilt APPROVES weiterhin mit Benefit, Process.\n'
    '- LIMITED_BY: Benefit -> Limit; Law -> Limit; Policy -> Limit. Eine Richtlinie gilt nur innerhalb eines Betrags, einer Frist oder einer Bedingung, etwa einer Vorlaufzeit oder einer Dauer. Für Leistungen und Gesetze gilt LIMITED_BY weiterhin mit Benefit und Law.\n'
    '- COVERS_COSTS: Company -> Benefit; ServiceProvider -> Benefit; Department -> Benefit. Eine organisatorische Einheit wie ein Betrieb oder eine Abteilung trägt die Kosten einer Leistung, etwa Weiterbildungsmaßnahmen. Für das Unternehmen mit Rechtsform gilt COVERS_COSTS weiterhin mit Company, für externe Träger mit ServiceProvider.\n'
    '- RECEIVES: Employee -> Benefit. Ein Mitarbeiter bekommt eine Leistung vom Unternehmen.\n'
    '- PERFORMS: Employee -> Process; Department -> Process. Eine Person oder Abteilung führt einen Schritt eines Prozesses aus.\n'
    '- HAS_STEP: Process -> Process. Ein Prozess umfasst einen Teilschritt in fester Reihenfolge.\n'
    '- USES: Employee -> System; Process -> System. Eine Person oder ein Prozess verwendet ein System, Formular oder einen Kanal.\n'
    '- FORWARDED_TO: System -> Department. Ein Antrag oder Formular wird an eine Abteilung zur Bearbeitung übermittelt.\n'
    '- REFERS_TO: Policy -> Law; Policy -> Policy; Policy -> System. Eine Richtlinie verweist auf ein Gesetz, eine Vereinbarung, eine andere Richtlinie oder auf ein Werkzeug, Formular oder Mittel, das sie regelt (z. B. Kassenrichtlinie und Barkasse, Reisekostenrichtlinie und mobile Endgeräte). Für Gesetze und Richtlinien gilt REFERS_TO weiterhin mit Law und Policy.\n'
    '- PROHIBITS: Policy -> Prohibition. Die Richtlinie verbietet dieses Verhalten oder schließt diese Sache oder diese Kosten aus.\n'
    '- PREVENTS: Policy -> Risk. Eine Richtlinie soll eine bestimmte Gefahr oder einen Schaden verhindern.\n'
    '- CONSULTS: Employee -> ServiceProvider; Employee -> Department. Ein Mitarbeiter wendet sich an eine Abteilung oder Stelle (z. B. Personalabteilung, zentrale Personalabteilung, Vorgesetzte), um Auskunft, Freigabe oder Unterstützung zu erhalten. Für externe Dienstleister gilt CONSULTS weiterhin mit ServiceProvider als Ziel.\n'
    '- CONTACTS: Employee -> Department. Ein Mitarbeiter wendet sich an eine Abteilung oder Stelle, um Auskunft, Klärung oder Freigabe zu erhalten, oder meldet dort einen Vorgang.\n'
    '- VALID_IN: Benefit -> Location. Eine Leistung gilt nur in einem bestimmten Land oder Arbeitsort bzw. wird dort genutzt.\n'
    '- GRANTS: Law -> Benefit. Ein Gesetz oder eine Vereinbarung begründet einen Anspruch auf eine Leistung.\n'
    '- PROVIDED_BY: Benefit -> ServiceProvider. Eine Leistung wird von einem externen Träger, Anbieter oder Vertragspartner erbracht bzw. gebucht.\n'
    '\n'
    'These are attributes, never entities: Policy.provision_text, Policy.provision_description, Policy.section_number, Policy.item_number, Law.item_number, Process.guidance_text, Benefit.explanation, Benefit.coverage_description, Benefit.item_number, Limit.value, Limit.condition, Limit.explanation, Prohibition.condition\n'
)
