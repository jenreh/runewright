"""The dialogs that correct and delete a document."""

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_documents.backend.models import LONGEST_SUBJECT
from runewright_documents.state.edit_state import EditState


def subject_dialog() -> rx.Component:
    return kit.dialog(
        rx.form(
            mn.stack(
                mn.text_input(
                    name="subject",
                    label=text("documents.subject"),
                    description=text("documents.subject_hint", name=EditState.name),
                    # The field keeps its own text. A field that waits for the server
                    # loses letters of a fast person.
                    default_value=EditState.subject,
                    error=EditState.subject_error,
                    max_length=LONGEST_SUBJECT,
                    custom_attrs={"data-autofocus": True, "autoComplete": "off"},
                ),
                kit.dialog_buttons(
                    kit.main_button(text("documents.subject_save"), type="submit"),
                    on_cancel=EditState.close,
                ),
                gap="lg",
            ),
            on_submit=EditState.save_subject,
        ),
        title=text("documents.confirm"),
        opened=EditState.dialog == "subject",
        on_close=EditState.close,
    )


def delete_dialog() -> rx.Component:
    return kit.dialog(
        mn.text(EditState.warning),
        kit.dialog_buttons(
            kit.main_button(
                text("documents.delete"), color="red", on_click=EditState.delete
            ),
            on_cancel=EditState.close,
        ),
        title=text("documents.delete_named", name=EditState.name),
        opened=EditState.dialog == "delete",
        on_close=EditState.close,
    )
