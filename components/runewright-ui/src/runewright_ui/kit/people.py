"""The people who belong to a project or have it open."""

import appkit_mantine as mn
import reflex as rx

from runewright_ui.texts import Language, text

_SHOWN = 3


def _person(name: str | rx.Var[str]) -> rx.Component:
    return mn.tooltip(mn.avatar(name=name, color="rune", size="sm"), label=name)


def people(
    names: list[str] | rx.vars.ArrayVar[list[str]], language: Language = "en"
) -> rx.Component:
    """Initials of at most three people, and the number of the others."""
    if isinstance(names, list):
        shown = [_person(name) for name in names[:_SHOWN]]
        more = len(names) - _SHOWN
        rest = [mn.text(text("people.more", language, count=more), size="sm")]
        return mn.group(*shown, *(rest if more > 0 else []), gap="xs")
    more = names.length() - _SHOWN
    return mn.group(
        rx.foreach(names[:_SHOWN], _person),
        rx.cond(
            more > 0, mn.text(text("people.more", language, count=more), size="sm")
        ),
        gap="xs",
    )
