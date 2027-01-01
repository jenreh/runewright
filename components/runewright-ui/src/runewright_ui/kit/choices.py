"""One of a few options, each with a short explanation."""

from collections.abc import Collection
from typing import Any

import appkit_mantine as mn
import reflex as rx

type Text = str | rx.Var[str]


def choices(
    *options: tuple[str, Text, Text], locked: Collection[str] = (), **props: Any
) -> rx.Component:
    """Cards of which exactly one is chosen.

    Args:
        *options: Value, title and explanation of each card.
        locked: The values that nobody can choose now. Their explanation says why.
        **props: Props for the group, such as ``label`` and ``on_change``.
    """
    cards = (
        mn.radio.card(
            rx.el.strong(title),
            rx.el.span(explanation),
            value=value,
            custom_attrs={"disabled": value in locked},
            class_name="rw-choice",
        )
        for value, title, explanation in options
    )
    return mn.radio.group(mn.box(*cards, class_name="rw-choices"), **props)
