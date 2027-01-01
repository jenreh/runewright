"""What waits for the person, and what the team does."""

from typing import Any

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_projects.state.projects_state import ProjectsState


def _activity(activity: Any) -> rx.Component:
    """A line for an `Activity`."""
    return rx.el.li(
        kit.person(activity.person, activity.user_id, size=28),
        mn.box(
            rx.el.strong(activity.name),
            f" {activity.what}",
            rx.el.small(activity.where),
        ),
    )


def news() -> rx.Component:
    """What waits for the person, and what the team does."""
    return rx.el.aside(
        rx.el.section(
            mn.title(text("projects.waiting"), order=2),
            rx.el.p(text("projects.nothing_waits")),
        ),
        rx.cond(
            ProjectsState.activities,
            rx.el.section(
                mn.title(text("projects.team"), order=2),
                rx.el.ul(
                    rx.foreach(ProjectsState.activities, _activity),
                    class_name="rw-team",
                ),
            ),
        ),
    )
