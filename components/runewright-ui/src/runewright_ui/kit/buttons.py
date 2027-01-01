"""Buttons. Each view has at most one main button."""

from typing import Any, Literal

import appkit_mantine as mn
import reflex as rx

from runewright_ui.language import text
from runewright_ui.texts import Language

_ICON_SIZE = 18


def _button(
    label: str | rx.Var[str],
    *,
    variant: Literal["filled", "default", "subtle"],
    icon: str = "",
    disabled: bool | rx.Var[bool] = False,
    hint: str | rx.Var[str] = "",
    **props: Any,
) -> rx.Component:
    if icon:
        props["left_section"] = rx.icon(icon, size=_ICON_SIZE)
    button = mn.button(label, variant=variant, **props)
    if disabled is False:
        return button
    if isinstance(hint, str) and not hint:
        raise ValueError("A disabled button needs a hint that says what is missing.")
    # A button with `disabled` gets no pointer events, so its hint would never show.
    # `data-disabled` only changes the look, so this button must not have an action
    # and must not send a form.
    for action in ("on_click", "type"):
        props.pop(action, None)
    blocked = mn.button(
        label,
        variant=variant,
        data_disabled=True,
        custom_attrs={"aria-disabled": True},
        **props,
    )
    return rx.cond(disabled, mn.tooltip(blocked, label=hint), button)


def main_button(label: str | rx.Var[str], **props: Any) -> rx.Component:
    """The filled button for the main action of a view.

    All buttons take ``icon``, ``disabled`` and ``hint``. A disabled button needs a
    hint that says what is missing.
    """
    return _button(label, variant="filled", **props)


def second_button(label: str | rx.Var[str], **props: Any) -> rx.Component:
    """The white button beside the main button."""
    return _button(label, variant="default", **props)


def quiet_button(
    label: str | rx.Var[str], *, color: str = "gray", **props: Any
) -> rx.Component:
    """The button without a border, e.g., "Decide later"."""
    return _button(label, variant="subtle", color=color, **props)


def icon_button(icon: str, label: str | rx.Var[str], **props: Any) -> rx.Component:
    """A button with only an icon. The label is a hint and the name of the button."""
    return mn.tooltip(
        mn.action_icon(rx.icon(icon, size=_ICON_SIZE), aria_label=label, **props),
        label=label,
    )


def remove_button(
    what: str | rx.Var[str],
    *,
    on_confirm: Any,
    language: Language | None = None,
    detail: str | rx.Var[str] | None = None,
    **props: Any,
) -> rx.Component:
    """A button that removes something after a second click.

    Args:
        what: The thing that is removed. The question names it.
        on_confirm: Event for the second click.
        language: Language of the question.
        detail: What else is gone then, below the question.
        **props: More props for the first button.
    """
    remove = text("action.remove", language)
    trigger = _button(remove, variant="subtle", color="red", icon="trash_2", **props)
    return mn.alert_dialog.root(
        mn.alert_dialog.trigger(trigger),
        mn.alert_dialog.content(
            mn.alert_dialog.title(text("remove.question", language, what=what)),
            *([mn.alert_dialog.description(detail)] if detail is not None else []),
            mn.alert_dialog.footer(
                cancel_label=text("action.cancel", language),
                action_label=remove,
                action_props={"color": "red"},
                on_action=on_confirm,
            ),
        ),
    )
