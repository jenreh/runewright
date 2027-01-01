"""The dialog to add or edit a model. Its fields follow the chosen service."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_models.backend.form import service_choices
from runewright_models.state.models_state import ModelsState

# These are variables of the browser here, which the type checker cannot see.
_DRAFT: Final[Any] = ModelsState.draft
_SERVICE: Final[Any] = ModelsState.service
_ERRORS: Final[Any] = ModelsState.errors


def _field(build: Any, name: str, label: str, **props: Any) -> rx.Component:
    """A field that shows its own problem."""
    return build(name=name, label=text(label), error=_ERRORS[name], **props)


def _provider() -> rx.Component:
    """Whose models, and where they run. Both together are the service."""
    return rx.fragment(
        mn.select(
            label=text("models.service"),
            error=_ERRORS["provider"],
            data=service_choices(),
            value=_SERVICE.choice,
            on_change=ModelsState.choose_provider,
            allow_deselect=False,
        ),
        rx.cond(
            _SERVICE.hosts.length() > 0,
            mn.radio.group(
                mn.group(
                    rx.foreach(
                        _SERVICE.hosts,
                        lambda host: mn.radio(value=host["value"], label=host["label"]),
                    ),
                    gap="lg",
                    mt="xs",
                ),
                label=text("models.host"),
                value=ModelsState.provider,
                on_change=ModelsState.choose_provider,
            ),
        ),
        mn.form.input(
            type="hidden", name="provider", value=ModelsState.provider, display="none"
        ),
    )


def _place(name: str, **props: Any) -> rx.Component:
    """A field that only some services need."""
    return rx.cond(
        _SERVICE.place.contains(name),
        _field(mn.text_input, name, f"models.{name}", **props),
    )


def _address() -> rx.Component:
    # Each service begins with its own address, so the field starts again with it.
    is_stored = ModelsState.provider == _DRAFT.provider
    return _place(
        "address",
        description=text("models.address_hint"),
        default_value=rx.cond(
            is_stored & (_DRAFT.address != ""), _DRAFT.address, _SERVICE.address
        ),
        on_blur=ModelsState.look_for_installed,
        key=ModelsState.provider,
    )


def _prices() -> rx.Component:
    def price(name: str) -> rx.Component:
        return _field(
            mn.number_input,
            name,
            f"models.{name}",
            default_value=getattr(_DRAFT, name),
            min=0,
            decimal_scale=4,
            step=0.1,
            flex=1,
        )

    return mn.stack(
        mn.group(price("input_price"), price("output_price"), align="flex-start"),
        mn.text(text("models.prices_hint"), size="sm", c="dimmed"),
        gap="xs",
    )


def _key() -> rx.Component:
    is_stored = _DRAFT.has_key & (ModelsState.provider == _DRAFT.provider)
    return _field(
        mn.password_input,
        "api_key",
        "models.key",
        description=rx.cond(
            is_stored, text("models.key_hint.stored"), _SERVICE.key_hint
        ),
        # The browser must not offer the password of the person.
        custom_attrs={"autoComplete": "new-password"},
    )


def model_dialog() -> rx.Component:
    return kit.dialog(
        rx.form(
            mn.stack(
                _provider(),
                _address(),
                _place(
                    "resource",
                    description=text("models.resource_hint"),
                    default_value=_DRAFT.resource,
                ),
                _place("project", default_value=_DRAFT.project),
                _place(
                    "region",
                    description=text("models.region_hint"),
                    default_value=_DRAFT.region,
                ),
                _field(
                    mn.autocomplete,
                    "model",
                    "models.name",
                    description=_SERVICE.model_hint,
                    data=ModelsState.installed,
                    default_value=_DRAFT.model,
                ),
                _field(
                    mn.text_input,
                    "title",
                    "models.title",
                    description=text("models.title_hint"),
                    default_value=_DRAFT.title,
                ),
                _key(),
                _prices(),
                kit.dialog_buttons(
                    kit.main_button(
                        rx.cond(
                            ModelsState.is_new, text("models.add"), text("action.save")
                        ),
                        type="submit",
                    ),
                    on_cancel=ModelsState.close,
                ),
                gap="lg",
            ),
            on_submit=ModelsState.save,
            # The fields keep what was typed, except when the dialog opens again.
            key=ModelsState.form_version,
        ),
        title=rx.cond(ModelsState.is_new, text("models.add"), text("models.edit")),
        opened=ModelsState.is_open,
        on_close=ModelsState.close,
    )
