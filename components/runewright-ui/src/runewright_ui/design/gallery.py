"""All colors, texts and components on one page, to compare them with the spec.

The page exists only in development. Its texts are therefore not in ``texts/``.
"""

from typing import NamedTuple

import appkit_mantine as mn
import reflex as rx

from runewright_ui import kit
from runewright_ui.design.icons import FALLBACK_ICON, TYPE_ICONS
from runewright_ui.design.tokens import COLORS, FONT_SIZES, KINDS, PEOPLE

_KINDS = [
    ("Device", "box"),
    ("Component", "cpu"),
    ("Specification", "gauge"),
    ("Standard", "badge_check"),
    ("Fault", "zap"),
    ("Hazard", "triangle_alert"),
    ("Role", "user"),
    ("Procedure", "wrench"),
]


_FILE = "operating_instructions_of_the_pump_unit_with_all_accessories_2026.pdf"


class _Visitor(NamedTuple):
    user_id: int
    name: str


_PEOPLE = [
    _Visitor(number, name)
    for number, name in enumerate(
        ("Lena K.", "Aiko R.", "Tom B.", "Jo F.", "Sam W."), 1
    )
]

_DOCUMENTS = [
    ("Pump station, manual", "PDF, German", "119"),
    ("Safety relay, wiring", "PDF, German", "52"),
    ("Fan, spare parts", "Scanned PDF, German and English", "42"),
]


class GalleryState(rx.State):
    """Opens and closes the example dialog."""

    is_dialog_open: bool = False

    @rx.event
    def set_dialog_open(self, value: bool) -> None:
        """Open or close the dialog."""
        self.is_dialog_open = value


def _swatch(name: str) -> rx.Component:
    return mn.group(
        mn.box(
            width="44px",
            height="44px",
            border="1px solid var(--rw-line)",
            border_radius="var(--rw-radius-8)",
            background_color=f"var(--rw-{name})",
        ),
        mn.text(name, size="sm"),
        gap="sm",
    )


def _colors() -> rx.Component:
    names = [
        *COLORS,
        *(f"kind-{number}" for number in range(1, len(KINDS) + 1)),
        *(f"person-{number}" for number in range(1, len(PEOPLE) + 1)),
    ]
    return kit.card(
        mn.simple_grid(*(_swatch(name) for name in names), cols=5, spacing="md"),
        title="Colors",
    )


def _texts() -> rx.Component:
    return kit.card(
        *(
            rx.el.p(
                f"{name}: Which faults does the safety relay show?",
                style={
                    "font_size": f"var(--rw-{name}-size)",
                    "line_height": f"var(--rw-{name}-line)",
                    "font_weight": f"var(--rw-{name}-weight)",
                    "letter_spacing": f"var(--rw-{name}-spacing)",
                },
            )
            for name in FONT_SIZES
        ),
        mn.text("Geist Mono: n412, im0077949, 58 of 89", ff="monospace"),
        title="Text sizes",
    )


def _buttons() -> rx.Component:
    saved = mn.notifications.show(title="Relation added", message="Saved.")
    return kit.card(
        mn.group(
            kit.main_button("Add the relation", icon="plus", on_click=saved),
            kit.second_button("Compare the two"),
            kit.quiet_button("Decide later"),
            kit.remove_button("Diskrepanzfehler", on_confirm=saved),
        ),
        mn.group(
            kit.main_button("Add", disabled=True, hint="Choose a relation first."),
            kit.second_button("Compare", disabled=True, hint="Choose two things."),
            kit.main_button("Add the relation", loading=True),
            kit.second_button("In a toolbar", size="sm", icon="search"),
            kit.icon_button("undo_2", "Undo"),
            kit.icon_button("share_2", "Share", size="lg"),
        ),
        title="Buttons",
    )


def _fields() -> rx.Component:
    return kit.card(
        mn.simple_grid(
            mn.text_input(label="Name", placeholder="Name of the thing"),
            mn.text_input(label="Value", error="Enter a number, e.g., 24."),
            mn.select(
                label="Relation",
                data=["has fault", "resolves fault"],
                placeholder="Choose a relation",
            ),
            mn.textarea(label="Reason", placeholder="Why is this right?"),
            cols=2,
            spacing="lg",
        ),
        mn.group(
            mn.segmented_control(data=["Page", "As read"], default_value="Page"),
            mn.checkbox(label="Quotes"),
            mn.switch(label="Page pictures", default_checked=True),
            gap="xl",
        ),
        kit.choices(
            ("read", "Read the documents", "Fill the graph with things and relations"),
            ("types", "Look for new types", "Propose what the ontology still lacks"),
            ("test", "Test with questions", "Compare answers with the expected ones"),
            label="What to do",
            default_value="read",
        ),
        title="Fields",
    )


def _labels() -> rx.Component:
    return kit.card(
        mn.group(
            *(
                kit.kind_label(name, kind=number, icon=icon)
                for number, (name, icon) in enumerate(_KINDS, 1)
            )
        ),
        mn.group(
            *(kit.state_label(state, person="Lena K.") for state in kit.FactState)
        ),
        mn.group(
            kit.counter(3),
            kit.counter(128),
            kit.people(_PEOPLE),
        ),
        mn.group(
            *(
                kit.person(each.name, each.user_id, size=size)
                for each, size in zip(_PEOPLE, (24, 28, 30, 34), strict=False)
            ),
            kit.hexagon(size=20, line_width=3.4),
            kit.hexagon(size=34, line_width=2.8, color="var(--rw-accent)"),
        ),
        mn.box(
            kit.long_name(rx.el.strong(_FILE, class_name="rw-long-name"), _FILE), w=220
        ),
        title="Labels",
    )


def _icons() -> rx.Component:
    return kit.card(
        mn.group(
            *(
                mn.tooltip(rx.icon(icon, size=20), label=", ".join(words))
                for icon, words in TYPE_ICONS.items()
            ),
            mn.tooltip(rx.icon(FALLBACK_ICON, size=20), label="No word fits"),
        ),
        title="Icons for types",
    )


def _table() -> rx.Component:
    return kit.card(
        kit.table(
            mn.table.thead(
                mn.table.tr(
                    mn.table.th("Document"),
                    mn.table.th("Type"),
                    mn.table.th("Pages", class_name="rw-number"),
                )
            ),
            mn.table.tbody(
                *(
                    mn.table.tr(
                        mn.table.td(name),
                        mn.table.td(kind),
                        mn.table.td(pages, class_name="rw-number"),
                    )
                    for name, kind, pages in _DOCUMENTS
                )
            ),
        ),
        title="Table",
    )


def _views() -> rx.Component:
    return mn.simple_grid(
        kit.card(
            kit.empty_view(
                "No documents yet",
                "Upload the first document to begin.",
                icon="file_text",
                action=kit.second_button("Upload", icon="upload"),
            ),
            title="Empty",
        ),
        kit.card(kit.loading_lines(4), title="Loading"),
        kit.card(kit.loading_page(), title="A page is loading"),
        cols=2,
        spacing="lg",
    )


def _dialog() -> rx.Component:
    return kit.card(
        mn.group(
            kit.second_button("Open", on_click=GalleryState.set_dialog_open(True))
        ),
        kit.dialog(
            mn.text_input(label="Name", placeholder="Name of the project"),
            kit.dialog_buttons(
                kit.main_button("Create the project"),
                on_cancel=GalleryState.set_dialog_open(False),
            ),
            title="Start with a question",
            opened=GalleryState.is_dialog_open,
            on_close=GalleryState.set_dialog_open(False),
        ),
        title="Dialog",
    )


def _docks() -> rx.Component:
    """Each state of the dock, in the order of the board."""
    names = ("Read", "Propose", "Consolidate", "Test", "Workshop", "Release")

    def dock(
        *buttons: rx.Component, state: str, title: str, line: str, at: int
    ) -> rx.Component:
        steps = [
            {
                "title": name,
                "percent": 100 if number < at else 60 if number == at else 0,
                "is_current": number == at,
            }
            for number, name in enumerate(names)
        ]
        has_cost = state in {"running", "paused"}
        return kit.run_dock(
            *buttons,
            state=state,
            title=title,
            line=line,
            steps=steps,
            count="58 of 89 passages" if has_cost else "",
            cost="$0.21",
        )

    return kit.card(
        mn.stack(
            kit.idle_dock(
                kit.main_button("Start a run"), line="Version 0.2.0 keeps all limits"
            ),
            dock(
                kit.second_button("Open run"),
                state="running",
                title="Testing version 0.3.0",
                line="Reading Pump station, page 26",
                at=3,
            ),
            dock(
                kit.second_button("Resume"),
                state="paused",
                title="Lena paused the test",
                line="Continues at passage 59",
                at=3,
            ),
            dock(
                kit.main_button("Decide now"),
                state="turn",
                title="Your team is next",
                line="3 decisions before the workshop",
                at=4,
            ),
            dock(
                kit.second_button("Keep results"),
                kit.main_button("Raise the limit"),
                state="stopped",
                title="Stopped at your limit of $0.20",
                line="Saved up to passage 52",
                at=3,
            ),
            dock(
                kit.second_button("Download"),
                kit.main_button("Open run"),
                state="finished",
                title="Version 0.3.0 is released",
                line="Model classes and rules are ready",
                at=6,
            ),
            gap="sm",
        ),
        title="Process dock",
    )


def gallery() -> rx.Component:
    """Return the page."""
    return mn.box(
        mn.notifications_provider(),
        mn.stack(
            mn.title("Design system", order=1),
            _colors(),
            _texts(),
            _buttons(),
            _fields(),
            _labels(),
            _icons(),
            _table(),
            _views(),
            _dialog(),
            _docks(),
            gap="lg",
        ),
        padding="var(--rw-space-24)",
        max_width="1280px",
    )
