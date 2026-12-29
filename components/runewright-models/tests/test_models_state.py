"""The events of the page Models. Only administrators can use them."""

import pytest
import reflex as rx
from runewright_models import ModelEntry
from runewright_models.state.models_state import ModelsState

from tests.support.projects import OWNER, READER, run

SECRET = "sk-very-secret"  # noqa: S105
HAIKU = {
    "provider": "anthropic",
    "model": "claude-haiku-5-5",
    "title": "",
    "api_key": SECRET,
    "input_price": "",
    "output_price": "",
}


@pytest.fixture
def state(signed_in, models) -> ModelsState:
    signed_in.users.users[OWNER].is_admin = True
    root = rx.State(_reflex_internal_init=True)
    found = root.get_substate(ModelsState.get_full_name().split("."))
    assert isinstance(found, ModelsState)
    return found


async def test_an_administrator_adds_changes_and_removes_a_model(state, models) -> None:
    await run(state, "load")
    assert (state.is_loading, state.has_models) == (False, False)

    await run(state, "add")
    assert (state.is_open, state.provider) == (True, "anthropic")
    await run(state, "save", HAIKU)
    assert not state.is_open
    [row] = state.rows
    assert (row.title, row.key) == ("Haiku 5.5", "Stored here")

    await run(state, "edit", row.id)
    assert (state.is_open, state.draft.has_key) == (True, True)
    await run(state, "save", HAIKU | {"title": "Quick one", "api_key": ""})
    [row] = state.rows
    assert (row.title, row.key) == ("Quick one", "Stored here")

    await run(state, "switch", row.id, False)
    assert not state.rows[0].is_active
    assert await models.offered("cloud") == []

    await run(state, "remove", row.id)
    assert not state.has_models


async def test_a_problem_is_shown_at_its_field(state) -> None:
    await run(state, "add")

    await run(state, "save", HAIKU | {"input_price": "1"})
    assert state.is_open
    assert set(state.errors) == {"output_price"}

    await run(state, "save", HAIKU | {"model": ""})
    assert state.errors["model"].endswith("e.g., claude-haiku-5-5.")

    await run(state, "choose_provider", "azure-openai")
    assert state.errors == {}
    assert state.service.place == ["resource"]


async def test_the_key_never_goes_to_the_browser_or_the_log(
    state, models, monkeypatch, caplog
) -> None:
    await run(state, "add")
    await run(state, "save", HAIKU)
    await run(state, "edit", state.rows[0].id)
    assert SECRET not in str(state.dict())

    async def broken(*_: object) -> None:
        raise OSError(SECRET)

    monkeypatch.setattr(models, "save", broken)
    events = await run(state, "save", HAIKU)

    assert "could not be saved" in str(events)
    assert state.is_open, "nothing that was typed is lost"
    assert SECRET not in caplog.text + str(events) + str(state.dict())


async def test_ollama_offers_what_it_has_installed(state, monkeypatch, models) -> None:
    async def installed(address: str) -> list[str]:
        return ["gemma3:12b"] if address == "http://localhost:11434/v1" else []

    monkeypatch.setattr(models, "installed", installed)
    await run(state, "add")

    [event] = await run(state, "choose_provider", "ollama")
    assert "look_for_installed" in str(event)
    await run(state, "look_for_installed", "http://localhost:11434/v1")
    assert state.installed == ["gemma3:12b"]

    # The names of another service would only confuse.
    await run(state, "choose_provider", "openai")
    assert state.installed == []


@pytest.mark.parametrize(
    ("event", "values"),
    [
        ("load", ()),
        ("save", (HAIKU,)),
        ("switch", (1, False)),
        ("remove", (1,)),
        ("look_for_installed", ("http://localhost:11434/v1",)),
    ],
)
async def test_nobody_else_can_do_anything(
    state, signed_in, models, event, values
) -> None:
    await models.save(ModelEntry(provider="anthropic", model="claude-haiku-5-5"))
    signed_in.user_id = READER

    events = await run(state, event, *values)

    assert "Berechtigung" in str(events)
    [kept] = await models.all()
    assert kept.is_active
    assert not state.has_models
