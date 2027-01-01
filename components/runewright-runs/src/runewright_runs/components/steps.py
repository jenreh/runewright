"""The six steps of a project as cards."""

from typing import Any, Final

import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_runs.state.runs_state import RunsState

_SIGNS: Final = {
    "read": "M5 4H19V20H5ZM8.5 9H15.5M8.5 13H15.5M8.5 17H12",
    "propose": "M12 4V20M4 12H20",
    "consolidate": "M4 5 12 12 20 5M12 12V20",
    "test": "M4 12.5 10 18 20 6",
    "workshop": "M5 11.5 12 5 19 11.5M5 19 12 12.5 19 19",
    "release": "M4 12H20M13 5 20 12 13 19",
}

_WHOLE: Final = "M16 2.5 27.7 9.25V22.75L16 29.5 4.3 22.75V9.25Z"
"""The sign of the app without its gaps, because a line grows along it."""


def _sign(step: Any) -> rx.Component:
    return rx.el.g(
        rx.el.path(
            d=rx.match(step.key, *_SIGNS.items(), ""),
        ),
        transform="translate(9.68 9.68) scale(.5263)",
        class_name="rw-step-sign",
    )


def _progress(step: Any) -> rx.Component:
    return rx.el.svg(
        rx.el.path(d=_WHOLE, class_name="rw-step-ring"),
        rx.el.path(
            d=_WHOLE,
            path_length=100,
            stroke_dasharray=f"{step.percent} 100",
            class_name="rw-step-progress",
        ),
        _sign(step),
        view_box="0 0 32 32",
        width="38",
        height="38",
        custom_attrs={"aria-hidden": True},
    )


def _step(step: Any) -> rx.Component:
    """A `StepCard`."""
    return rx.el.li(
        rx.el.header(
            rx.cond(
                step.is_current,
                _progress(step),
                kit.hexagon(
                    _sign(step), size=38, line_width=2.6, color="var(--rw-step-color)"
                ),
            ),
            rx.el.h2(step.title),
            rx.el.span(step.state),
        ),
        rx.el.strong(step.result),
        rx.el.p(step.detail),
        custom_attrs={
            "data-level": step.level,
            "aria-current": rx.cond(step.is_current, "step", "false"),
        },
    )


def steps() -> rx.Component:
    """Where the project is."""
    return rx.el.ol(
        rx.foreach(RunsState.steps, _step),
        class_name="rw-steps",
        custom_attrs={"aria-label": text("run.steps")},
    )
