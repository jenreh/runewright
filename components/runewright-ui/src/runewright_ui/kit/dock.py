"""The process dock: what runs in the open project, on every page of it."""

from typing import Any, Final

import reflex as rx

from runewright_ui.kit.hexagon import SIDES, hexagon
from runewright_ui.language import text

_PAUSE: Final = "M8 6.5H10.6V17.5H8ZM13.4 6.5H16V17.5H13.4Z"
_PLAY: Final = "M9 6.5 18 12 9 17.5Z"
_DIAMOND: Final = "M12 5 19 12 12 19 5 12Z"
_WARNING: Final = "M12 5V13.5M12 18.4V18.6"
_CHECK: Final = "M5 12.5 10 17.5 19 7.5"


def idle_dock(*buttons: Any, line: str | rx.Var[str]) -> rx.Component:
    """The dock while nothing runs. It is white, so nothing draws attention.

    Args:
        *buttons: At most one button that starts a run.
        line: The last result.
    """
    return rx.el.footer(
        hexagon(size=30, line_width=2.6),
        rx.el.strong(text("dock.idle")),
        rx.el.span(line),
        *buttons,
        class_name="rw-dock",
        custom_attrs={"aria-label": text("dock.title")},
    )


def _icon(state: str | rx.Var[str]) -> rx.Component:
    """The sign in the middle: 26 px if it is filled, 24 px if it is a line."""

    def filled(shape: str) -> rx.Component:
        return rx.el.g(rx.el.path(d=shape), transform="translate(9.5 9.5) scale(.5417)")

    def line(shape: str) -> rx.Component:
        return rx.el.g(
            rx.el.path(d=shape),
            transform="translate(10 10) scale(.5)",
            class_name="rw-dock-line",
        )

    return rx.match(
        state,
        ("paused", filled(_PLAY)),
        ("turn", line(_DIAMOND)),
        ("stopped", line(_WARNING)),
        ("finished", line(_CHECK)),
        filled(_PAUSE),
    )


def _ring(steps: Any, state: str | rx.Var[str]) -> rx.Component:
    """Six sides for six steps. The side of a step grows with its progress."""
    sides: Any = rx.Var.create(list(SIDES))

    def side(step: Any, number: rx.Var[int]) -> rx.Component:
        return rx.el.path(
            d=sides[number],
            path_length=100,
            stroke_dasharray=f"{step.percent} 100",
            custom_attrs={"data-current": step.is_current},
        )

    return rx.el.svg(
        rx.el.path(d="".join(SIDES), class_name="rw-dock-ring"),
        rx.el.g(rx.foreach(steps, side), class_name="rw-dock-sides"),
        _icon(state),
        view_box="0 0 32 32",
        width="64",
        height="64",
        custom_attrs={"aria-hidden": True},
    )


def _step(step: Any) -> rx.Component:
    return rx.el.li(
        rx.el.i(rx.el.i(style={"width": f"{step.percent}%"})),
        rx.el.span(step.title),
        custom_attrs={"aria-current": rx.cond(step.is_current, "step", "false")},
    )


def run_dock(
    *buttons: Any,
    state: str | rx.Var[str],
    title: str | rx.Var[str],
    line: str | rx.Var[str],
    steps: Any,
    count: str | rx.Var[str] = "",
    cost: str | rx.Var[str] = "",
) -> rx.Component:
    """The dark dock while a run is active, waits for a person or has just finished.

    Args:
        *buttons: One or two buttons. The filled one is the next step.
        state: ``running``, ``paused``, ``turn``, ``stopped`` or ``finished``.
        title: What runs.
        line: What the run does now, or why it does not go on.
        steps: The six steps. Each has a ``title``, its ``percent`` and
            ``is_current``.
        count: How far the current step is.
        cost: What the run has cost so far.
    """
    return rx.el.footer(
        rx.el.div(
            _ring(steps, state),
            rx.el.div(
                rx.el.strong(title, custom_attrs={"role": "status"}),
                rx.el.span(line),
            ),
            class_name="rw-dock-state",
        ),
        rx.el.ol(
            rx.foreach(steps, _step),
            custom_attrs={"aria-label": text("run.steps")},
        ),
        rx.el.div(
            rx.cond(count, rx.el.p(count, rx.el.br(), cost)),
            *buttons,
            class_name="rw-dock-end",
        ),
        class_name="rw-dock rw-dock-run",
        custom_attrs={"data-state": state, "aria-label": text("dock.title")},
    )
