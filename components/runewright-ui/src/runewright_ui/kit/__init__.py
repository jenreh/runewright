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
from runewright_ui.kit.labels import FactState, counter, kind_label, state_label
from runewright_ui.kit.people import people
from runewright_ui.kit.surfaces import card, empty_view, loading_lines, table

__all__ = [
    "FactState",
    "card",
    "counter",
    "empty_view",
    "icon_button",
    "kind_label",
    "loading_lines",
    "main_button",
    "people",
    "quiet_button",
    "remove_button",
    "second_button",
    "state_label",
    "table",
]
