"""Cards, tables and what a page shows while it is empty or loading."""

from typing import Any

import appkit_mantine as mn
import reflex as rx

from runewright_ui.design.tokens import COLORS

_EMPTY_ICON_SIZE = 32


def card(
    *children: Any, title: str | rx.Var[str] = "", class_name: str = "", **props: Any
) -> rx.Component:
    """A white area with a line around it."""
    heading = [] if isinstance(title, str) and not title else [mn.title(title, order=3)]
    return mn.paper(
        mn.stack(*heading, *children, gap="md"),
        class_name=f"rw-card {class_name}".strip(),
        **props,
    )


def table(*children: Any, **props: Any) -> rx.Component:
    """A table with a header that stays visible and numbers of the same width.

    Columns with numbers get the class ``rw-number``. ``mn.table`` always sends its
    own defaults, so the theme cannot set these values.
    """
    defaults: dict[str, Any] = {
        "sticky_header": True,
        "tabular_nums": True,
        "horizontal_spacing": "md",
        "vertical_spacing": "sm",
        "highlight_on_hover_color": COLORS["row-hover"],
    }
    return mn.table(*children, **{**defaults, **props})


def empty_view(
    title: str, description: str, *, icon: str, action: rx.Component | None = None
) -> rx.Component:
    """Say why a view is empty and offer one action."""
    return mn.empty_state(
        mn.empty_state.indicator(rx.icon(icon, size=_EMPTY_ICON_SIZE)),
        mn.empty_state.title(title),
        mn.empty_state.description(description),
        *([mn.empty_state.actions(action)] if action else []),
    )


def loading_lines(count: int) -> rx.Component:
    """Gray lines in place of a text that is still loading."""
    return mn.stack(
        *(mn.skeleton(height="16px") for _ in range(count)),
        gap="sm",
        class_name="rw-loading",
        custom_attrs={"aria-hidden": True},
    )
