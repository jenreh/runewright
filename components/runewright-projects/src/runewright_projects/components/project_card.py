"""The card of a project."""

from typing import Any

import appkit_mantine as mn
import reflex as rx
from reflex_components_core.react_router import link
from runewright_ui import kit
from runewright_ui.addresses import page
from runewright_ui.language import text


def _picture(card: Any) -> rx.Component:
    """The questions around the ontology, which does not exist yet."""

    def line(spot: Any) -> rx.Component:
        return rx.el.line(
            x1=card.middle[0],
            y1=card.middle[1],
            x2=spot[0],
            y2=spot[1],
            stroke="var(--rw-accent)",
            stroke_width="1.7",
        )

    def circle(spot: Any) -> rx.Component:
        return rx.el.circle(
            cx=spot[0],
            cy=spot[1],
            r="6.5",
            fill="var(--rw-picture-ground)",
            stroke="var(--rw-picture-ring)",
            stroke_width="1.8",
            stroke_dasharray="3 2.4",
        )

    return rx.el.svg(
        rx.el.path(
            d=card.outline,
            fill="none",
            stroke="var(--rw-picture-line)",
            stroke_width="1.2",
        ),
        rx.foreach(card.circles, line),
        rx.el.circle(
            cx=card.middle[0], cy=card.middle[1], r="13", fill="var(--rw-accent)"
        ),
        rx.foreach(card.circles, circle),
        view_box="0 0 460 190",
        class_name="rw-picture",
        custom_attrs={"aria-hidden": True},
    )


def project_card(card: Any) -> rx.Component:
    """A `Card` as a link to its project."""
    return link(
        _picture(card),
        mn.box(
            mn.box(
                mn.box(mn.title(card.name, order=2), mn.box(card.summary)),
                kit.people(card.members),
                class_name="rw-project-head",
            ),
            mn.box(
                mn.box(
                    kit.hexagon(size=34, line_width=2.8),
                    card.state,
                    class_name="rw-project-state",
                ),
                mn.box(
                    rx.el.div(rx.el.strong(text("projects.no_test"))),
                    rx.el.small(text("projects.no_test_hint")),
                    class_name="rw-project-result",
                ),
                class_name="rw-project-foot",
            ),
            class_name="rw-project-text",
        ),
        to=page(f"/p/{card.slug}/documents"),
        class_name="rw-project",
    )
