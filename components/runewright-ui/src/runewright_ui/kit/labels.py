"""Small labels: the kind of a thing, the state of a fact and a counter."""

from enum import StrEnum
from typing import Any

import appkit_mantine as mn
import reflex as rx

from runewright_ui.design.tokens import KINDS
from runewright_ui.language import text
from runewright_ui.texts import Language

_ICON_SIZE = 16


class FactState(StrEnum):
    """Where a fact comes from."""

    FOUND = "found"
    CHECKED = "checked"
    ADDED = "added"
    JOINED = "joined"
    DRAFT = "draft"


_STATE_ICONS = {
    FactState.FOUND: "file_text",
    FactState.CHECKED: "check",
    FactState.ADDED: "plus",
    FactState.JOINED: "merge",
    FactState.DRAFT: "pencil",
}


def kind_label(
    name: str | rx.Var[str],
    *,
    kind: int | rx.Var[int],
    icon: str | rx.Var[str],
) -> rx.Component:
    """Icon and name of a type in the color of its kind.

    Args:
        name: Name of the type.
        kind: Number of the color, from 1 to 8.
        icon: Name of the icon, see ``design/icons.py``.
    """
    if isinstance(kind, int) and not 1 <= kind <= len(KINDS):
        raise ValueError(f"A kind is a number from 1 to {len(KINDS)}, not {kind}.")
    return mn.badge(
        name,
        left_section=rx.icon(icon, size=_ICON_SIZE),
        class_name="rw-kind",
        style={
            "--kind": f"var(--rw-kind-{kind})",
            "--kind-fill": f"var(--rw-kind-{kind}-fill)",
        },
    )


def _state(state: FactState, person: Any, language: Language | None) -> rx.Component:
    return mn.badge(
        text(f"state.{state}", language, person=person),
        left_section=rx.icon(_STATE_ICONS[state], size=_ICON_SIZE),
        class_name="rw-state",
        custom_attrs={"data-state": str(state)},
    )


def state_label(
    state: FactState | rx.Var[str],
    *,
    person: str | rx.Var[str] = "",
    language: Language | None = None,
) -> rx.Component:
    """Say where a fact comes from, e.g., "Checked by Lena K."."""
    if isinstance(state, FactState):
        return _state(state, person, language)
    return rx.match(
        state,
        *((str(each), _state(each, person, language)) for each in FactState),
        rx.fragment(),
    )


def counter(count: int | rx.vars.NumberVar[int]) -> rx.Component:
    """The number of things that wait for a person. It is hidden at 0."""
    label = mn.badge(count, class_name="rw-counter")
    if isinstance(count, int):
        return label if count else rx.fragment()
    return rx.cond(count > 0, label)
