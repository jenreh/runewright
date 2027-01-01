"""Dialogs in the middle of the window."""

from typing import Any

import appkit_mantine as mn
import reflex as rx

from runewright_ui.kit.buttons import second_button
from runewright_ui.language import text
from runewright_ui.texts import Language


def dialog(
    *children: Any,
    title: str | rx.Var[str],
    opened: bool | rx.Var[bool],
    on_close: Any,
    language: Language | None = None,
    **props: Any,
) -> rx.Component:
    """A dialog with a title and a button that closes it."""
    return mn.modal(
        mn.stack(*children, gap="lg"),
        title=title,
        opened=opened,
        on_close=on_close,
        close_button_props={"aria-label": text("action.close", language)},
        **props,
    )


def dialog_buttons(
    action: rx.Component, *, on_cancel: Any, language: Language | None = None
) -> rx.Component:
    """The last line of a dialog: "Cancel" and the *action*."""
    return mn.box(
        second_button(
            text("action.cancel", language), type="button", on_click=on_cancel
        ),
        action,
        class_name="rw-dialog-buttons",
    )
