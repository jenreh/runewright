"""The questions for a new project."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_projects.backend.models import ENOUGH_QUESTIONS, LONGEST_QUESTION
from runewright_projects.state.new_project_state import NewProjectState

# A variable of the browser here, which the type checker cannot see
_QUESTIONS: Final[Any] = NewProjectState.questions


def _question(question: rx.vars.ObjectVar[dict[str, str]]) -> rx.Component:
    return rx.el.li(
        rx.el.span(question["number"]), question["text"], key=question["number"]
    )


def _progress() -> rx.Component:
    """Say how far the new project is."""
    values = {"count": _QUESTIONS.length(), "enough": ENOUGH_QUESTIONS}
    return rx.match(
        NewProjectState.progress,
        *(
            (step, text(f"projects.progress.{step}", **values))
            for step in ("none", "some", "ready", "created")
        ),
        "",
    )


def start_card() -> rx.Component:
    """The questions for a new project."""
    return rx.el.section(
        mn.title(text("projects.start"), order=2),
        rx.el.p(text("projects.start_hint")),
        rx.form(
            mn.text_input(
                name="question",
                placeholder=text("projects.question_example"),
                aria_label=text("projects.question"),
                custom_attrs={"maxLength": LONGEST_QUESTION, "autoComplete": "off"},
                flex="1 1 220px",
            ),
            kit.main_button(text("projects.add"), type="submit", size="lg"),
            on_submit=NewProjectState.add_question,
            reset_on_submit=True,
        ),
        rx.el.ol(rx.foreach(NewProjectState.last_questions, _question)),
        mn.box(
            mn.box(
                mn.box(
                    *(
                        rx.el.span(
                            custom_attrs={"data-done": _QUESTIONS.length() > number}
                        )
                        for number in range(ENOUGH_QUESTIONS)
                    ),
                    class_name="rw-pips",
                    custom_attrs={"aria-hidden": True},
                ),
                rx.el.span(
                    _progress(),
                    class_name="rw-progress",
                    custom_attrs={"role": "status"},
                ),
            ),
            rx.cond(
                NewProjectState.is_ready,
                kit.main_button(
                    text("projects.create"), on_click=NewProjectState.open_dialog
                ),
            ),
            class_name="rw-start-foot",
        ),
        class_name="rw-start",
    )
