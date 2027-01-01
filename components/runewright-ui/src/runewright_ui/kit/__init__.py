"""General components for all pages, see section 8 of the design system.

Inputs, dialogs and side panels need no function here. The theme gives them
their look, so pages use them directly from ``appkit_mantine``.
"""

from runewright_ui.kit.buttons import (
    icon_button,
    main_button,
    quiet_button,
    remove_button,
    second_button,
)
from runewright_ui.kit.choices import choices
from runewright_ui.kit.dialogs import dialog, dialog_buttons
from runewright_ui.kit.dock import idle_dock, run_dock
from runewright_ui.kit.hexagon import hexagon
from runewright_ui.kit.labels import FactState, counter, kind_label, state_label
from runewright_ui.kit.long_name import long_name
from runewright_ui.kit.people import people, person
from runewright_ui.kit.surfaces import (
    card,
    empty_view,
    loading_lines,
    loading_page,
    table,
)

__all__ = [
    "FactState",
    "card",
    "choices",
    "counter",
    "dialog",
    "dialog_buttons",
    "empty_view",
    "hexagon",
    "icon_button",
    "idle_dock",
    "kind_label",
    "loading_lines",
    "loading_page",
    "long_name",
    "main_button",
    "people",
    "person",
    "quiet_button",
    "remove_button",
    "run_dock",
    "second_button",
    "state_label",
    "table",
]
