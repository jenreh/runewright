"""The page Models, on which administrators set up the models."""

import pytest
from runewright_models.components.models_page import models_page_content
from runewright_ui.texts import text

PAGE = str(models_page_content())


@pytest.mark.parametrize(
    "key",
    [
        "models.page",
        "models.page_hint",
        "models.add",
        "models.empty",
        "models.receiver",
        "models.price",
        "models.price_hint",
        "models.offered",
    ],
)
def test_the_page_has_all_parts(key: str) -> None:
    assert text(key) in PAGE


@pytest.mark.parametrize(
    "field",
    [
        "title",
        "provider",
        "model",
        "address",
        "resource",
        "project",
        "region",
        "api_key",
        "input_price",
        "output_price",
    ],
)
def test_each_field_is_sent_and_shows_its_problem(field: str) -> None:
    assert f'name:"{field}"' in PAGE
    assert f'errors_rx_state_?.["{field}"]' in PAGE


def test_radio_buttons_choose_where_the_models_run() -> None:
    start = PAGE.index("jsx(Radio.Group,{")

    assert text("models.host") in PAGE[start : start + 2000]
    assert "jsx(Radio,{" in PAGE[start:]


def test_the_field_for_the_key_is_empty_and_hidden() -> None:
    start = PAGE.index("jsx(PasswordInput,{")
    field = PAGE[start : start + 700]

    assert '"new-password"' in field
    assert "defaultValue" not in field


def test_only_administrators_see_the_page() -> None:
    assert "is_admin" in PAGE[:400]


def test_the_table_scrolls_inside_of_its_card() -> None:
    """As a plain prop, the width would be CSS and make the container wider."""
    start = PAGE.index("jsx(Table.ScrollContainer,{")
    container = PAGE[start : PAGE.index("jsx(Table,{", start)]

    assert "minWidth:900" in container
    assert "css" not in container
