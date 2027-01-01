"""The page Projects, see section 4.1 of the UI spec."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text
from runewright_ui.timer import timer

from runewright_projects.components.create_dialog import create_dialog
from runewright_projects.components.member_dialogs import delete_dialog, people_dialog
from runewright_projects.components.news import news
from runewright_projects.components.project_card import project_card
from runewright_projects.components.start_card import start_card
from runewright_projects.state.members_state import MembersState
from runewright_projects.state.projects_state import ProjectsState

# A variable of the browser here, which the type checker cannot see
_PROJECTS: Final[Any] = ProjectsState.projects

_REFRESH_SECONDS: Final = 60


def projects_page_content() -> rx.Component:
    """All projects of a person, what waits for them, and their team."""
    return mn.box(
        rx.el.section(
            mn.title(text("projects.title"), order=1),
            rx.cond(
                ProjectsState.is_loading,
                kit.loading_lines(4),
                mn.box(
                    rx.foreach(ProjectsState.cards, project_card),
                    start_card(),
                    class_name="rw-cards",
                ),
            ),
        ),
        news(),
        create_dialog(),
        people_dialog(),
        delete_dialog(),
        timer(seconds=_REFRESH_SECONDS, on_tick=ProjectsState.load_projects),
        class_name="rw-projects",
    )


def invite_button() -> rx.Component:
    """The button of the page in the header."""
    return kit.second_button(
        text("projects.invite_people"),
        on_click=MembersState.invite_people,
        disabled=~_PROJECTS.bool(),
        hint=text("projects.invite_hint"),
    )
