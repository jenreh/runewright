"""The page Models: a table, and a dialog to add or edit a model."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from appkit_user.authentication.components.components import requires_admin
from runewright_ui import kit
from runewright_ui.language import text

from runewright_models.components.model_dialog import model_dialog
from runewright_models.state.models_state import ModelsState

_COLUMNS: Final = ("model", "service", "receiver", "price", "key", "offered")


def _two_lines(first: Any, second: Any) -> rx.Component:
    return mn.stack(first, mn.text(second, size="sm", c="dimmed"), gap="0")


def _heading(column: str) -> rx.Component | str:
    name = text(f"models.{column}")
    # The table shows both prices of a model as one value.
    return _two_lines(name, text("models.price_hint")) if column == "price" else name


def _row(row: Any) -> rx.Component:
    """A `Row`."""
    return mn.table.tr(
        mn.table.td(_two_lines(mn.text(row.title, fw=600), row.model)),
        mn.table.td(row.service),
        mn.table.td(row.receiver),
        mn.table.td(_two_lines(mn.text(row.price), row.price_from)),
        mn.table.td(
            mn.text(row.key, c=rx.cond(row.is_key_missing, "red", "inherit")),
        ),
        mn.table.td(
            mn.switch(
                checked=row.is_active,
                on_change=ModelsState.switch(row.id),
                aria_label=text("models.offer", name=row.title),
            )
        ),
        mn.table.td(
            mn.group(
                kit.icon_button(
                    "pencil",
                    text("action.edit", what=row.title),
                    variant="subtle",
                    on_click=ModelsState.edit(row.id),
                ),
                kit.remove_button(
                    row.title, on_confirm=ModelsState.remove(row.id), size="sm"
                ),
                wrap="nowrap",
                justify="flex-end",
                gap="xs",
            )
        ),
    )


def _table() -> rx.Component:
    return kit.card(
        mn.text_input(
            placeholder=text("models.filter"),
            aria_label=text("models.filter"),
            left_section=rx.icon("search", size=16),
            on_change=ModelsState.search,
            maw=320,
        ),
        rx.cond(
            ModelsState.rows,
            mn.table.scroll_container(
                kit.table(
                    mn.table.thead(
                        mn.table.tr(
                            *(mn.table.th(_heading(key)) for key in _COLUMNS),
                            mn.table.th(),
                        )
                    ),
                    mn.table.tbody(rx.foreach(ModelsState.rows, _row)),
                    sticky_header=False,
                ),
                # The wrapper does not know these props, and would make CSS of them.
                custom_attrs={"minWidth": 900, "type": "native"},
            ),
            mn.text(text("models.no_match"), c="dimmed"),
        ),
    )


def _add_button() -> rx.Component:
    return kit.main_button(text("models.add"), icon="plus", on_click=ModelsState.add)


def models_page_content() -> rx.Component:
    """All models of the app. The events check that only administrators use them."""
    return requires_admin(
        mn.stack(
            mn.group(
                mn.title(text("models.page"), order=1),
                rx.cond(ModelsState.has_models, _add_button()),
                justify="space-between",
            ),
            mn.text(text("models.page_hint"), c="dimmed", maw=760),
            rx.cond(
                ModelsState.is_loading,
                kit.loading_lines(4),
                rx.cond(
                    ModelsState.has_models,
                    _table(),
                    kit.empty_view(
                        text("models.empty"),
                        text("models.empty_hint"),
                        icon="cpu",
                        action=_add_button(),
                    ),
                ),
            ),
            gap="lg",
            p="30px 32px 32px",
        ),
        model_dialog(),
    )
