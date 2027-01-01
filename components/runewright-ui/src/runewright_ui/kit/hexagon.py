"""The sign of the app: six sides for the six steps of a project."""

from typing import Final

import reflex as rx

SIDES: Final = (
    "M17.17 3.17L26.52 8.57",
    "M27.69 10.6L27.69 21.4",
    "M26.52 23.43L17.17 28.82",
    "M14.83 28.82L5.48 23.43",
    "M4.31 21.4L4.31 10.6",
    "M5.48 8.57L14.83 3.17",
)
"""From the top to the right and around, on a field of 32 by 32."""


def hexagon(
    *children: rx.Component,
    size: int,
    line_width: float,
    color: str = "var(--rw-line-strong)",
) -> rx.Component:
    """Draw the six sides. Gray sides are steps that are not finished.

    A small hexagon needs a thicker line, because the line is scaled with it.

    Args:
        *children: Shapes in the middle, on a field of 32 by 32.
        size: Width and height in px.
        line_width: Width of the sides on the field of 32 by 32.
        color: Color of the sides.
    """
    return rx.el.svg(
        rx.el.path(
            d="".join(SIDES), fill="none", stroke=color, stroke_width=line_width
        ),
        *children,
        view_box="0 0 32 32",
        width=size,
        height=size,
        flex="none",
        custom_attrs={"aria-hidden": True},
    )
