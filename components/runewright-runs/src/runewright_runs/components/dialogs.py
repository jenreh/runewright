"""The dialogs that start a run and set its cost limit."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from appkit_user.authentication.components.components import requires_admin
from reflex_components_core.react_router import link
from runewright_models import MODELS_PAGE
from runewright_ui import kit
from runewright_ui.addresses import page
from runewright_ui.language import text

from runewright_runs.backend.models import LONGEST_GOAL
from runewright_runs.state.control_state import ControlState
from runewright_runs.state.new_run_state import NewRunState

# This is a variable of the browser here, which the type checker cannot see.
_OFFER: Final[Any] = NewRunState.offer


def _section(title: str, *children: Any) -> rx.Component:
    return rx.el.section(rx.el.h3(title), *children)


def _kinds() -> rx.Component:
    return kit.choices(
        ("read", text("start.read"), text("start.read_hint")),
        ("types", text("start.types"), text("start.types_hint")),
        ("test", text("start.test"), text("start.test_locked")),
        locked=["test"],
        value=NewRunState.kind,
        on_change=NewRunState.choose_kind,
        custom_attrs={"aria-label": text("start.kind")},
    )


def _document(document: Any) -> rx.Component:
    """A `DocumentChoice`."""
    return rx.el.label(
        mn.checkbox(
            checked=document.is_chosen,
            disabled=document.state != "",
            on_change=NewRunState.toggle(document.id),
        ),
        rx.el.strong(document.name),
        rx.el.span(document.state),
        rx.el.code(document.size),
    )


def _documents() -> rx.Component:
    return rx.el.section(
        rx.el.header(
            rx.el.h3(text("start.documents")),
            rx.cond(
                _OFFER.documents,
                kit.quiet_button(
                    rx.cond(_OFFER.has_all, text("start.none"), text("start.all")),
                    color="rune",
                    size="sm",
                    type="button",
                    on_click=NewRunState.choose_all,
                ),
            ),
        ),
        rx.cond(
            _OFFER.documents,
            mn.box(
                rx.foreach(_OFFER.documents, _document), class_name="rw-new-run-list"
            ),
            rx.el.p(text("start.no_documents")),
        ),
    )


def _model() -> rx.Component:
    """The models that the project can use, and who gets the text."""
    return rx.cond(
        _OFFER.models,
        _section(
            text("start.model"),
            mn.select(
                data=_OFFER.models,
                value=NewRunState.model,
                on_change=NewRunState.choose_model,
                allow_deselect=False,
                w=320,
                custom_attrs={"aria-label": text("start.model")},
            ),
            rx.el.small(_OFFER.receiver),
        ),
        _section(
            text("start.model"),
            rx.el.p(text("start.no_models")),
            requires_admin(link(text("start.add_model"), to=page(MODELS_PAGE))),
        ),
    )


def _settings() -> rx.Component:
    passes = [
        {"value": "1", "label": text("start.pass.one")},
        {"value": "2", "label": text("start.pass.two")},
    ]
    return mn.box(
        rx.cond(
            NewRunState.kind == "read",
            rx.fragment(
                _section(text("start.ontology"), rx.el.p(_OFFER.version)),
                _section(
                    text("start.passes"),
                    mn.segmented_control(
                        data=passes,
                        value=NewRunState.passes,
                        on_change=NewRunState.choose_passes,
                        custom_attrs={"aria-label": text("start.passes")},
                    ),
                ),
            ),
        ),
        _model(),
        class_name="rw-new-run-settings",
    )


def _goal() -> rx.Component:
    return mn.textarea(
        name="goal",
        label=text("start.goal"),
        description=text("start.goal_hint"),
        autosize=True,
        min_rows=2,
        max_rows=6,
        max_length=LONGEST_GOAL,
    )


def new_run_dialog() -> rx.Component:
    """The dialog "New analysis"."""
    return kit.dialog(
        rx.form(
            _kinds(),
            _documents(),
            rx.cond(NewRunState.kind == "types", _goal()),
            _settings(),
            rx.cond(
                NewRunState.error,
                mn.alert(NewRunState.error, color="red", variant="light"),
            ),
            rx.el.footer(
                rx.el.div(rx.el.strong(_OFFER.summary), rx.el.span(_OFFER.cost)),
                kit.second_button(
                    text("action.cancel"), type="button", on_click=NewRunState.close
                ),
                kit.main_button(
                    text("start.start"),
                    type="submit",
                    disabled=_OFFER.refusal != "",
                    hint=_OFFER.refusal,
                    miw=110,
                ),
                class_name="rw-dialog-buttons",
            ),
            on_submit=NewRunState.start,
            class_name="rw-new-run",
        ),
        title=text("run.new"),
        opened=NewRunState.is_open,
        on_close=NewRunState.close,
        size=740,
    )


def limit_dialog() -> rx.Component:
    """The dialog for the cost limit of the active run."""
    return kit.dialog(
        rx.form(
            mn.stack(
                mn.number_input(
                    name="limit",
                    label=text("run.limit_field"),
                    description=ControlState.limit_hint,
                    # The field keeps its own text. A field that waits for the server
                    # loses digits of a fast person.
                    default_value=ControlState.limit,
                    error=ControlState.limit_error,
                    min=0,
                    decimal_scale=2,
                    step=1,
                    custom_attrs={"data-autofocus": True, "autoComplete": "off"},
                ),
                kit.dialog_buttons(
                    kit.main_button(text("run.limit_save"), type="submit"),
                    on_cancel=ControlState.close_limit,
                ),
                gap="lg",
            ),
            on_submit=ControlState.save_limit,
        ),
        title=text("run.limit_set"),
        opened=ControlState.is_limit_open,
        on_close=ControlState.close_limit,
        size=460,
    )
