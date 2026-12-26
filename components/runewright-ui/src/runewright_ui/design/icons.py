"""Icons for the types of an ontology.

Each project has its own types, so code looks for a fitting icon by name. A person
can choose another one later.
"""

import re
from typing import Final

FALLBACK_ICON: Final = "shapes"

TYPE_ICONS: Final[dict[str, tuple[str, ...]]] = {
    "box": (
        "device",
        "product",
        "equipment",
        "machine",
        "gerät",
        "produkt",
        "maschine",
    ),
    "cpu": ("component", "module", "part", "komponente", "bauteil", "modul"),
    "puzzle": ("accessory", "option", "zubehör"),
    "badge_check": ("standard", "norm", "certificate", "zertifikat"),
    "gauge": ("specification", "property", "kennwert", "eigenschaft", "messwert"),
    "plug": ("interface", "connector", "terminal", "schnittstelle", "anschluss"),
    "zap": ("fault", "error", "störung", "fehler"),
    "lightbulb": ("indicator", "signal", "display", "anzeige"),
    "triangle_alert": ("hazard", "risk", "warning", "gefahr", "gefährdung", "risiko"),
    "user": ("role", "person", "employee", "rolle", "mitarbeiter"),
    "users": ("team", "department", "group", "abteilung", "gruppe"),
    "code_xml": ("software", "program", "firmware", "programm"),
    "wrench": ("procedure", "task", "maintenance", "tätigkeit", "aufgabe", "wartung"),
    "building_2": ("organization", "company", "building", "unternehmen", "gebäude"),
    "door_open": ("room", "raum"),
    "map_pin": ("place", "location", "site", "ort", "standort"),
    "book_open": ("document", "manual", "dokument", "anleitung", "handbuch"),
    "scale": ("law", "regulation", "gesetz", "vorschrift", "verordnung"),
    "file_check": ("policy", "rule", "guideline", "richtlinie", "regel"),
    "ban": ("prohibition", "verbot"),
    "circle_check": ("right", "permission", "recht", "erlaubnis"),
    "calendar": ("event", "date", "deadline", "termin", "frist"),
    "factory": ("plant", "factory", "anlage", "werk"),
    "package": ("material", "package", "verpackung"),
    "layers": ("system", "assembly", "baugruppe"),
    "settings_2": ("setting", "parameter", "mode", "einstellung", "betriebsart"),
    "thermometer": ("temperature", "temperatur"),
    "ruler": ("dimension", "size", "maß", "abmessung"),
    "flask_conical": ("substance", "chemical", "stoff", "kältemittel"),
    "truck": ("supplier", "delivery", "lieferant", "lieferung"),
    "shield": ("protection", "safety", "schutz", "sicherheit"),
    "clipboard_list": ("process", "checklist", "prozess", "checkliste"),
    "banknote": ("cost", "amount", "price", "kosten", "betrag", "preis"),
    "tag": ("category", "label", "kategorie"),
}
"""Icon and the words it fits, in lower case."""

_ICON_OF: Final = {word: icon for icon, words in TYPE_ICONS.items() for word in words}
_LONGEST_FIRST: Final = sorted(_ICON_OF, key=len, reverse=True)

_SHORTEST_ENDING: Final = 5
"""Shorter words occur by chance at the end of other words, e.g., "law" in "outlaw"."""


def _icon_for_name(name: str) -> str | None:
    words = re.findall(r"[A-ZÄÖÜ]?[a-zäöüß]+|[A-ZÄÖÜ]+", name)
    if not words:
        return None
    last = words[-1].lower()
    if last in _ICON_OF:
        return _ICON_OF[last]
    return next(
        (
            _ICON_OF[word]
            for word in _LONGEST_FIRST
            if len(word) >= _SHORTEST_ENDING and last.endswith(word)
        ),
        None,
    )


def icon_for(*names: str) -> str:
    """Return the icon for a type. The first name that fits decides.

    The last word of a name counts, because it says what the thing is, e.g., a
    "safety standard" is a standard. German compounds work in the same way.
    """
    return next(
        (icon for name in names if (icon := _icon_for_name(name))), FALLBACK_ICON
    )
