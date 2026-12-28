"""The dialog for a new project."""

from typing import Final

import appkit_mantine as mn
import reflex as rx
from runewright.models import DEFAULT_MODEL
from runewright_ui import kit
from runewright_ui.texts import LANGUAGES, text

from runewright_projects.backend.models import ENOUGH_QUESTIONS
from runewright_projects.state.new_project_state import NewProjectState

_PROVIDER: Final = DEFAULT_MODEL.partition(":")[0].capitalize()
"""Receives the documents of a project with the cloud profile."""


def _profile_choice() -> rx.Component:
    return kit.choices(
        ("local", text("projects.profile.local"), text("projects.profile.local_hint")),
        (
            "cloud",
            text("projects.profile.cloud"),
            text("projects.profile.cloud_hint", provider=_PROVIDER),
        ),
        label=text("projects.profile"),
        default_value="local",
        on_change=NewProjectState.choose_profile,
    )


def create_dialog() -> rx.Component:
    return kit.dialog(
        rx.form(
            mn.stack(
                mn.text_input(
                    name="name",
                    label=text("projects.name"),
                    error=NewProjectState.name_error,
                    custom_attrs={"maxLength": 80, "data-autofocus": True},
                ),
                mn.textarea(
                    name="questions",
                    label=text("projects.questions"),
                    description=text("projects.questions_hint"),
                    default_value=NewProjectState.question_lines,
                    error=NewProjectState.questions_error,
                    autosize=True,
                    min_rows=ENOUGH_QUESTIONS,
                    max_rows=10,
                ),
                mn.checkbox.group(
                    mn.group(
                        *(
                            mn.checkbox(
                                name=each, value=each, label=text(f"language.{each}")
                            )
                            for each in LANGUAGES
                        ),
                        gap="lg",
                    ),
                    label=text("projects.languages"),
                    default_value=list(LANGUAGES),
                    error=NewProjectState.languages_error,
                ),
                _profile_choice(),
                rx.cond(
                    NewProjectState.profile == "cloud",
                    mn.checkbox(
                        name="customer_agreed",
                        label=text("projects.agreement", provider=_PROVIDER),
                        error=NewProjectState.customer_agreed_error,
                    ),
                ),
                kit.dialog_buttons(
                    kit.main_button(
                        text("projects.create"),
                        type="submit",
                        loading=NewProjectState.is_saving,
                    ),
                    on_cancel=NewProjectState.close_dialog,
                ),
                gap="lg",
            ),
            on_submit=NewProjectState.create,
        ),
        title=text("projects.new"),
        opened=NewProjectState.is_dialog_open,
        on_close=NewProjectState.close_dialog,
    )
