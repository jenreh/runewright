# Generated from majorel-policies.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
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


class AppliesToEdge(content.Fact, type='APPLIES_TO'):
    """Eine Richtlinie gilt für eine Person, Personengruppe, einen Ort oder eine organisatorische Einheit
    (Department) wie Betrieb oder Abteilung. Allowed: Policy to Employee; Policy to Location; Policy to
    Company; Law to Employee; Policy to Department."""


class IsResponsibleForEdge(content.Fact, type='IS_RESPONSIBLE_FOR'):
    """Eine Abteilung oder Person trägt die Verantwortung für eine Richtlinie. Allowed: Department to
    Policy; Employee to Policy."""


class ApprovesEdge(content.Fact, type='APPROVES'):
    """Eine Person genehmigt eine Leistung, etwa eine Business Class Reise durch das zuständige
    GL-Mitglied. Für Abteilungen gilt APPROVES weiterhin mit Benefit, Process. Allowed: Department to
    Benefit; Department to Process; Employee to Process; Employee to Benefit."""


class LimitedByEdge(content.Fact, type='LIMITED_BY'):
    """Eine Richtlinie gilt nur innerhalb eines Betrags, einer Frist oder einer Bedingung, etwa einer
    Vorlaufzeit oder einer Dauer. Für Leistungen und Gesetze gilt LIMITED_BY weiterhin mit Benefit und
    Law. Allowed: Benefit to Limit; Law to Limit; Policy to Limit."""


class CoversCostsEdge(content.Fact, type='COVERS_COSTS'):
    """Eine organisatorische Einheit wie ein Betrieb oder eine Abteilung trägt die Kosten einer Leistung,
    etwa Weiterbildungsmaßnahmen. Für das Unternehmen mit Rechtsform gilt COVERS_COSTS weiterhin mit
    Company, für externe Träger mit ServiceProvider. Allowed: Company to Benefit; ServiceProvider to
    Benefit; Department to Benefit."""


class ReceivesEdge(content.Fact, type='RECEIVES'):
    """Ein Mitarbeiter bekommt eine Leistung vom Unternehmen. Allowed: Employee to Benefit."""


class PerformsEdge(content.Fact, type='PERFORMS'):
    """Eine Person oder Abteilung führt einen Schritt eines Prozesses aus. Allowed: Employee to Process;
    Department to Process."""


class HasStepEdge(content.Fact, type='HAS_STEP'):
    """Ein Prozess umfasst einen Teilschritt in fester Reihenfolge. Allowed: Process to Process."""


class UsesEdge(content.Fact, type='USES'):
    """Eine Person oder ein Prozess verwendet ein System, Formular oder einen Kanal. Allowed: Employee to
    System; Process to System."""


class ForwardedToEdge(content.Fact, type='FORWARDED_TO'):
    """Ein Antrag oder Formular wird an eine Abteilung zur Bearbeitung übermittelt. Allowed: System to
    Department."""


class RefersToEdge(content.Fact, type='REFERS_TO'):
    """Eine Richtlinie verweist auf ein Gesetz, eine Vereinbarung, eine andere Richtlinie oder auf ein
    Werkzeug, Formular oder Mittel, das sie regelt (z. B. Kassenrichtlinie und Barkasse,
    Reisekostenrichtlinie und mobile Endgeräte). Für Gesetze und Richtlinien gilt REFERS_TO weiterhin
    mit Law und Policy. Allowed: Policy to Law; Policy to Policy; Policy to System."""


class ProhibitsEdge(content.Fact, type='PROHIBITS'):
    """Die Richtlinie verbietet dieses Verhalten oder schließt diese Sache oder diese Kosten aus. Allowed:
    Policy to Prohibition."""


class PreventsEdge(content.Fact, type='PREVENTS'):
    """Eine Richtlinie soll eine bestimmte Gefahr oder einen Schaden verhindern. Allowed: Policy to Risk."""


class ConsultsEdge(content.Fact, type='CONSULTS'):
    """Ein Mitarbeiter wendet sich an eine Abteilung oder Stelle (z. B. Personalabteilung, zentrale
    Personalabteilung, Vorgesetzte), um Auskunft, Freigabe oder Unterstützung zu erhalten. Für externe
    Dienstleister gilt CONSULTS weiterhin mit ServiceProvider als Ziel. Allowed: Employee to
    ServiceProvider; Employee to Department."""


class ContactsEdge(content.Fact, type='CONTACTS'):
    """Ein Mitarbeiter wendet sich an eine Abteilung oder Stelle, um Auskunft, Klärung oder Freigabe zu
    erhalten, oder meldet dort einen Vorgang. Allowed: Employee to Department."""


class ValidInEdge(content.Fact, type='VALID_IN'):
    """Eine Leistung gilt nur in einem bestimmten Land oder Arbeitsort bzw. wird dort genutzt. Allowed:
    Benefit to Location."""


class GrantsEdge(content.Fact, type='GRANTS'):
    """Ein Gesetz oder eine Vereinbarung begründet einen Anspruch auf eine Leistung. Allowed: Law to
    Benefit."""


class ProvidedByEdge(content.Fact, type='PROVIDED_BY'):
    """Eine Leistung wird von einem externen Träger, Anbieter oder Vertragspartner erbracht bzw. gebucht.
    Allowed: Benefit to ServiceProvider."""


# Things


class Company(Thing, labels=['Entity', 'Company'], primary_label="Entity"):
    """Eine rechtlich selbständige Gesellschaft mit eigener Rechtsform, etwa Arbeitgeber oder
    Konzerngesellschaft, für die eine Regel gilt oder die einen Vorgang trägt. Department für
    Abteilungen, Betriebe oder Bereiche ohne eigene Rechtsform, z. B. Personalabteilung oder ZFV; eine
    Gesellschaft mit eigener Rechtsform bleibt Company."""

    covers_costs: list[Benefit] = ogm.Relation(relationship='COVERS_COSTS', direction="OUTGOING", target='Benefit', edge_model='CoversCostsEdge')


class Department(Thing, labels=['Entity', 'Department'], primary_label="Entity"):
    """Eine organisatorische Einheit ohne eigene Rechtsform, etwa Abteilung, Sekretariat, Betrieb,
    Geschäftsführung, Team oder Gremium, die Aufgaben, Genehmigungen oder Prozessschritte verantwortet.
    Employee für eine einzelne Person oder Personengruppe in ihrer Rolle; Company für eine Gesellschaft
    mit eigener Rechtsform. Eine Einheit wie Corporate HR oder Geschäftsführung bleibt Department, auch
    wenn Personen für sie handeln."""

    is_responsible_for: list[Policy] = ogm.Relation(relationship='IS_RESPONSIBLE_FOR', direction="OUTGOING", target='Policy', edge_model='IsResponsibleForEdge')
    approves: list[Thing] = ogm.Relation(relationship='APPROVES', direction="OUTGOING", target='Thing', edge_model='ApprovesEdge')
    covers_costs: list[Benefit] = ogm.Relation(relationship='COVERS_COSTS', direction="OUTGOING", target='Benefit', edge_model='CoversCostsEdge')
    performs: list[Process] = ogm.Relation(relationship='PERFORMS', direction="OUTGOING", target='Process', edge_model='PerformsEdge')


class Employee(Thing, labels=['Entity', 'Employee'], primary_label="Entity"):
    """Eine Rolle oder Gruppe von Menschen, etwa Mitarbeitende, Vorgesetzte, Entsandte oder mitreisende
    Familienangehörige. Der Name einer einzelnen Person ist kein Ding, er gehört zu Other; Department
    für Einheiten wie Personalabteilung, Management oder Geschäftsführung, auch wenn Personen sie
    vertreten."""

    is_responsible_for: list[Policy] = ogm.Relation(relationship='IS_RESPONSIBLE_FOR', direction="OUTGOING", target='Policy', edge_model='IsResponsibleForEdge')
    approves: list[Thing] = ogm.Relation(relationship='APPROVES', direction="OUTGOING", target='Thing', edge_model='ApprovesEdge')
    receives: list[Benefit] = ogm.Relation(relationship='RECEIVES', direction="OUTGOING", target='Benefit', edge_model='ReceivesEdge')
    performs: list[Process] = ogm.Relation(relationship='PERFORMS', direction="OUTGOING", target='Process', edge_model='PerformsEdge')
    uses: list[System] = ogm.Relation(relationship='USES', direction="OUTGOING", target='System', edge_model='UsesEdge')
    consults: list[Thing] = ogm.Relation(relationship='CONSULTS', direction="OUTGOING", target='Thing', edge_model='ConsultsEdge')
    contacts: list[Department] = ogm.Relation(relationship='CONTACTS', direction="OUTGOING", target='Department', edge_model='ContactsEdge')


class Location(Thing, labels=['Entity', 'Location'], primary_label="Entity"):
    """Ein Land, Ort oder Arbeitsort, in dem eine Regel gilt oder ein Vorgang stattfindet, etwa Heimat-
    oder Gastland, Homeoffice oder auswärtige Tätigkeitsstätte. Company für den Arbeitgeber mit
    Rechtsform; Location ist ein geografischer oder tätigkeitsbezogener Ort."""


class Policy(Thing, labels=['Entity', 'Policy'], primary_label="Entity"):
    """Eine vom Unternehmen selbst gesetzte verbindliche Regel, etwa Richtlinie, Betriebsvereinbarung,
    Datenschutzrichtlinie, Nutzungsbedingungen oder ein Grundsatz wie Vier-Augen-Prinzip, die festlegt,
    für wen und wo sie gilt und welche Pflichten, Verbote, Ziele, Ausnahmen, Ausschlüsse oder Sanktionen
    sie enthält. Law für Normen von außen oder vereinbarte Verträge wie Gesetz, Tarifvertrag,
    Einzelvertrag oder Rahmenvertrag, auch wenn eine interne Regel auf sie verweist; Process für Abläufe
    mit festen Schritten."""

    provision_text: str | None = None
    provision_description: str | None = None
    section_number: str | None = None
    item_number: str | None = None
    applies_to: list[Thing] = ogm.Relation(relationship='APPLIES_TO', direction="OUTGOING", target='Thing', edge_model='AppliesToEdge')
    limited_by: list[Limit] = ogm.Relation(relationship='LIMITED_BY', direction="OUTGOING", target='Limit', edge_model='LimitedByEdge')
    refers_to: list[Thing] = ogm.Relation(relationship='REFERS_TO', direction="OUTGOING", target='Thing', edge_model='RefersToEdge')
    prohibits: list[Prohibition] = ogm.Relation(relationship='PROHIBITS', direction="OUTGOING", target='Prohibition', edge_model='ProhibitsEdge')
    prevents: list[Risk] = ogm.Relation(relationship='PREVENTS', direction="OUTGOING", target='Risk', edge_model='PreventsEdge')


class Law(Thing, labels=['Entity', 'Law'], primary_label="Entity"):
    """Eine von außen gesetzte oder mit Dritten vereinbarte verbindliche Norm, etwa Gesetz, Verordnung,
    ausländische Vorschrift, Tarifvertrag, Rahmen- oder Einzelvertrag, Arbeitsvertrag, Rechtsgebiete wie
    Immigration, Sozialversicherung oder Steuern sowie steuerliche Regeln wie Vorsteuerabzug. Policy für
    Regeln, die das Unternehmen selbst setzt, auch wenn sie Gesetze umsetzen; Benefit für die Leistung,
    die der Mitarbeiter daraus erhält."""

    item_number: str | None = None
    applies_to: list[Employee] = ogm.Relation(relationship='APPLIES_TO', direction="OUTGOING", target='Employee', edge_model='AppliesToEdge')
    limited_by: list[Limit] = ogm.Relation(relationship='LIMITED_BY', direction="OUTGOING", target='Limit', edge_model='LimitedByEdge')
    grants: list[Benefit] = ogm.Relation(relationship='GRANTS', direction="OUTGOING", target='Benefit', edge_model='GrantsEdge')


class Process(Thing, labels=['Entity', 'Process'], primary_label="Entity"):
    """Ein Ablauf mit mehreren Schritten, die nacheinander von bestimmten Personen oder Stellen ausgeführt
    werden, etwa Dienstreise, Entsendung (Lang- oder Kurzzeit), Versetzung, Reisekostenabrechnung oder
    Genehmigungsverfahren; ein einzelner Antrag, der ihn durchläuft, ist ein Vorgang dieses Ablaufs.
    System für das Werkzeug, Formular oder den Kanal, über den der Ablauf läuft, auch wenn er ein Portal
    nutzt; Policy für Grundsätze ohne feste Schrittfolge wie Vier-Augen-Prinzip."""

    guidance_text: str | None = None
    has_step: list[Process] = ogm.Relation(relationship='HAS_STEP', direction="OUTGOING", target='Process', edge_model='HasStepEdge')
    uses: list[System] = ogm.Relation(relationship='USES', direction="OUTGOING", target='System', edge_model='UsesEdge')


class System(Thing, labels=['Entity', 'System'], primary_label="Entity"):
    """Ein Mittel oder Datenbestand, über den bzw. in dem ein Vorgang erfasst, eingereicht, gespeichert
    oder gemeldet wird, etwa IT-Anwendung, Kanal wie Telefon oder Teams, Formular, Nachweis wie eine
    Aufenthaltserlaubnis, Protokoll oder Datensatz wie Bankstammdaten. Process für die Abfolge der
    Schritte mit Zuständigen, z. B. die Reisekostenabrechnung; organisatorische Einheiten wie HR gehören
    zu Department."""

    forwarded_to: list[Department] = ogm.Relation(relationship='FORWARDED_TO', direction="OUTGOING", target='Department', edge_model='ForwardedToEdge')


class Benefit(Thing, labels=['Entity', 'Benefit'], primary_label="Entity"):
    """Eine Leistung, ein Vorteil, eine Zahlung, Sachleistung oder Maßnahme, die das Unternehmen dem
    Mitarbeiter gewährt, etwa Reisekosten, Unterkunft, Mietwagen, Arbeitsmittel, Weiterbildung wie
    Gruppen- oder Einzelunterricht, flexible Arbeitsmodelle oder Einmalzahlung. Law für gesetzliche
    Ansprüche und steuerliche Regeln wie Vorsteuererstattung, doppelte Haushaltsführung oder gesetzliche
    Rentenversicherung; ServiceProvider ist der Träger; Limit ist nur der Betrag oder die Frist."""

    explanation: str | None = None
    coverage_description: str | None = None
    item_number: str | None = None
    limited_by: list[Limit] = ogm.Relation(relationship='LIMITED_BY', direction="OUTGOING", target='Limit', edge_model='LimitedByEdge')
    valid_in: list[Location] = ogm.Relation(relationship='VALID_IN', direction="OUTGOING", target='Location', edge_model='ValidInEdge')
    provided_by: list[ServiceProvider] = ogm.Relation(relationship='PROVIDED_BY', direction="OUTGOING", target='ServiceProvider', edge_model='ProvidedByEdge')


class Limit(Thing, labels=['Entity', 'Limit'], primary_label="Entity"):
    """Ein Betrag, Höchstsatz, eine Frist, nachgewiesene Höhe oder eine Voraussetzung wie Ausbildung,
    betriebliche Notwendigkeit oder Einreiseanforderung, die unter einer genannten Bedingung gilt.
    Benefit für die Leistung selbst, die der Mitarbeiter erhält; Limit ist nur die Zahl, Frist oder
    Bedingung dazu."""

    value: str | None = None
    condition: str | None = None
    explanation: str | None = None


class Risk(Thing, labels=['Entity', 'Risk'], primary_label="Entity"):
    """Eine Gefahr oder ein möglicher Schaden, den eine Regel oder ein Verbot verhindern soll. Policy für
    die Regel selbst, die verbietet oder vorschreibt; Prohibition für das verbotene Verhalten selbst wie
    Belästigung; Risk ist die Gefahr, gegen die sich eine Regel richtet."""


class ServiceProvider(Thing, labels=['Entity', 'ServiceProvider'], primary_label="Entity"):
    """Eine externe Organisation, Behörde oder ein Geschäftspartner, der eine Leistung erbringt,
    finanziert, beauftragt oder als Auftraggeber bzw. Vertragspartner auftritt, etwa Reisebüro,
    Umzugsunternehmen, Sozialversicherungsträger, Familienkasse oder Auswärtiges Amt. Company für die
    eigene Gesellschaft, für die die Regel gilt; ServiceProvider ist ein fremder Erbringer, Träger oder
    Partner, die Leistung selbst gehört zu Benefit."""

    covers_costs: list[Benefit] = ogm.Relation(relationship='COVERS_COSTS', direction="OUTGOING", target='Benefit', edge_model='CoversCostsEdge')


class Prohibition(Thing, labels=['Entity', 'Prohibition'], primary_label="Entity"):
    """Etwas, das eine Regel verbietet, ausschließt oder nicht bezahlt, etwa ein verbotenes Verhalten wie
    Bestechung, ein verbotener Gegenstand oder nicht erstattete Kosten. Risk für die Gefahr oder den
    Schaden, den eine Regel verhindern soll; Benefit für Leistungen, die gewährt werden; Policy für die
    Regel selbst."""

    condition: str | None = None


THINGS = [Company, Department, Employee, Location, Policy, Law, Process, System, Benefit, Limit, Risk, ServiceProvider, Prohibition]
RELATIONS = [AppliesToEdge, IsResponsibleForEdge, ApprovesEdge, LimitedByEdge, CoversCostsEdge, ReceivesEdge, PerformsEdge, HasStepEdge, UsesEdge, ForwardedToEdge, RefersToEdge, ProhibitsEdge, PreventsEdge, ConsultsEdge, ContactsEdge, ValidInEdge, GrantsEdge, ProvidedByEdge]
ALL = [*content.CONTENT, *THINGS, *RELATIONS]
