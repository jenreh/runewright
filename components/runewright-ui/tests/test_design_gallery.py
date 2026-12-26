"""The page /design shows everything that the design system has."""

import inspect

import pytest
from runewright_ui import kit
from runewright_ui.design import gallery
from runewright_ui.design.tokens import COLORS, FONT_SIZES


@pytest.fixture(scope="module")
def page() -> str:
    return str(gallery.gallery())


@pytest.mark.parametrize("name", kit.__all__)
def test_every_component_is_shown(name: str) -> None:
    assert f"kit.{name}" in inspect.getsource(gallery)


@pytest.mark.parametrize("name", [*COLORS, "kind-1", "kind-8"])
def test_every_color_is_shown(name: str, page: str) -> None:
    assert f"var(--rw-{name})" in page


@pytest.mark.parametrize("name", FONT_SIZES)
def test_every_text_size_is_shown(name: str, page: str) -> None:
    assert f"var(--rw-{name}-size)" in page


def test_the_dialog_can_be_opened_and_closed() -> None:
    state = gallery.GalleryState(_reflex_internal_init=True)

    state.set_dialog_open(True)
    assert state.is_dialog_open

    state.set_dialog_open(False)
    assert not state.is_dialog_open
