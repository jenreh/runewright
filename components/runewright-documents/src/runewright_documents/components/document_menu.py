"""What an editor can do with one document."""

from typing import Any

import appkit_mantine as mn
import reflex as rx
from runewright_ui.language import text

from runewright_documents.state.edit_state import EditState


def document_menu(document_id: Any, name: Any) -> rx.Component:
    """The same menu in the list and in the preview. Readers do not see it."""
    menu = mn.menu(
        mn.menu.target(
            mn.action_icon(
                rx.icon("ellipsis", size=18),
                aria_label=text("documents.actions", name=name),
                variant="subtle",
                color="gray",
            )
        ),
        mn.menu.dropdown(
            mn.menu.item(
                text("documents.subject_edit"),
                left_section=rx.icon("pencil", size=16),
                on_click=EditState.ask_for_subject(document_id),
            ),
            mn.menu.item(
                text("documents.read_again"),
                left_section=rx.icon("refresh_cw", size=16),
                on_click=EditState.read_again(document_id),
            ),
            mn.menu.divider(),
            mn.menu.item(
                text("documents.delete"),
                left_section=rx.icon("trash_2", size=16),
                color="red",
                on_click=EditState.ask_to_delete(document_id),
            ),
        ),
        position="bottom-end",
    )
    return rx.cond(EditState.can_edit, menu)
