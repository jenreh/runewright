"""The events of the page, the dock and the dialog."""

from datetime import UTC, datetime

import pytest
import reflex as rx
from reflex.istate.data import ReflexURL, RouterData
from runewright_runs.backend.models import RunStatus
from runewright_runs.state.control_state import ControlState
from runewright_runs.state.new_run_state import NewRunState
from runewright_runs.state.runs_state import RunsState

from tests.support.projects import EDITOR, READER, STRANGER, run
from tests.support.runs import HAIKU, OWN, TYPES


def _open(root: rx.State, path: str) -> None:
    root.router = RouterData(url=ReflexURL(f"http://localhost:8080{path}"))


@pytest.fixture
def root(signed_in, runs, slug, clock) -> rx.State:
    clock.time = datetime.now(UTC)  # the page compares the runs with the time of today
    signed_in.user_id = EDITOR
    root = rx.State(_reflex_internal_init=True)
    _open(root, f"/p/{slug}/runs")
    return root


@pytest.fixture
async def shown(root) -> RunsState:
    return await root.get_state(RunsState)


@pytest.fixture
async def control(root) -> ControlState:
    return await root.get_state(ControlState)


@pytest.fixture
async def dialog(root) -> NewRunState:
    return await root.get_state(NewRunState)


# ── Look ───────────────────────────────────────────────────────────────────


async def test_a_project_without_a_run(shown) -> None:
    await run(shown, "refresh")

    assert (shown.is_loading, shown.is_missing) == (False, False)
    assert (shown.dock.state, shown.page, shown.history) == ("idle", None, [])
    assert shown.seconds == 20


async def test_the_page_follows_a_run(shown, runs, slug, worker) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await run(shown, "refresh")
    assert shown.seconds == 2, "a run that works is shown with little delay"
    assert shown.page.title == "Looking for new types"

    await worker().work()
    await run(shown, "refresh")

    assert (shown.dock.state, shown.seconds) == ("finished", 20)
    assert shown.page.title == "Version 0.1.0 is drafted"
    assert [row.state for row in shown.history] == ["finished"]


async def test_the_other_pages_only_need_the_dock(
    root, shown, runs, slug, monkeypatch
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    _open(root, f"/p/{slug}/documents")

    async def not_needed(*_: object) -> None:
        pytest.fail("the list of all runs is only on the page Runs")

    monkeypatch.setattr(runs, "earlier", not_needed)
    await run(shown, "refresh")

    assert shown.dock.state == "running"


async def test_an_earlier_run_has_its_own_address(root, shown, runs, slug) -> None:
    first = await runs.start(EDITOR, slug, TYPES)
    await runs.end(EDITOR, slug, first)
    last = await runs.start(EDITOR, slug, TYPES)
    _open(root, f"/p/{slug}/runs/{first}")

    await run(shown, "refresh")

    assert (shown.page.id, shown.dock.run_id) == (first, last)
    assert shown.shows_other_run, "the page needs the dock for the active run"


async def test_the_page_of_the_active_run_needs_no_dock(shown, runs, slug) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await run(shown, "refresh")

    assert not shown.shows_other_run


async def test_an_earlier_run_needs_no_dock_when_nothing_runs(
    root, shown, runs, slug
) -> None:
    first = await runs.start(EDITOR, slug, TYPES)
    await runs.end(EDITOR, slug, first)
    last = await runs.start(EDITOR, slug, TYPES)
    await runs.end(EDITOR, slug, last)
    _open(root, f"/p/{slug}/runs/{first}")

    await run(shown, "refresh")

    assert not shown.shows_other_run


async def test_an_unknown_run_does_not_hide_the_dock(root, shown, runs, slug) -> None:
    await runs.start(EDITOR, slug, TYPES)
    _open(root, f"/p/{slug}/runs/99")

    await run(shown, "refresh")

    assert (shown.is_missing, shown.page) == (True, None)
    assert shown.dock.state == "running"
    assert shown.shows_other_run, "nothing else shows the active run"


async def test_a_stranger_sees_nothing(shown, runs, slug, signed_in) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await run(shown, "refresh")
    signed_in.user_id = STRANGER

    await run(shown, "refresh")

    assert (shown.dock.state, shown.page, shown.history) == ("idle", None, [])


async def test_a_fault_of_the_database_keeps_what_was_seen(
    shown, runs, slug, monkeypatch
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await run(shown, "refresh")

    async def broken(*_: object) -> None:
        raise OSError

    monkeypatch.setattr(runs, "look", broken)
    await run(shown, "refresh")

    assert shown.dock.state == "running"


# ── Control ────────────────────────────────────────────────────────────────


async def test_a_person_pauses_resumes_and_ends_a_run(control, runs, slug) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await run(control.parent_state, "refresh")

    await run(control, "pause")
    assert (control.dock.state, control.dock.title) == (
        "paused",
        "Lena K. paused the search",
    )
    await run(control, "resume")
    assert control.dock.state == "running"
    await run(control, "end")
    assert control.dock.state == "idle"

    # Somebody else was faster.
    assert "has changed in the meantime" in str(await run(control, "pause"))


async def test_a_person_deletes_an_earlier_run(control, runs, slug) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await runs.end(EDITOR, slug, run_id)
    await run(control.parent_state, "refresh")

    assert not await run(control, "delete", run_id)

    assert control.history == []
    assert "does not exist" in str(await run(control, "delete", run_id))


async def test_deleting_the_run_of_the_address_leaves_it(
    root, control, runs, slug
) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await runs.end(EDITOR, slug, run_id)
    _open(root, f"/p/{slug}/runs/{run_id}")
    await run(control.parent_state, "refresh")

    (event,) = await run(control, "delete", run_id)

    assert f"/p/{slug}/runs" in str(event)


async def test_a_reader_cannot_stop_a_run(control, runs, slug, signed_in) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    signed_in.user_id = READER
    await run(control.parent_state, "refresh")

    assert "does not exist" in str(await run(control, "pause"))
    assert (await runs.look(EDITOR, slug, run_id)).run.status == RunStatus.WAITING


@pytest.mark.parametrize("limit", ["", "abc", "0", "nan"])
async def test_a_limit_must_be_a_number_above_the_cost(
    control, runs, slug, limit
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await run(control.parent_state, "refresh")
    await run(control, "ask_for_limit")
    assert (control.is_limit_open, control.limit) == (True, 5)

    assert not await run(control, "save_limit", {"limit": limit})

    assert control.is_limit_open
    assert control.limit_error.startswith("The limit must be higher")


async def test_a_new_limit_is_saved(control, runs, slug) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await run(control.parent_state, "refresh")
    await run(control, "ask_for_limit")

    await run(control, "save_limit", {"limit": "7.50"})

    assert not control.is_limit_open
    assert (await runs.look(EDITOR, slug, run_id)).run.cost_limit == 7.5


async def test_a_draft_can_be_downloaded(
    control, runs, slug, worker, signed_in
) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    signed_in.user_id = READER
    await run(control.parent_state, "refresh")

    (event,) = await run(control, "download", run_id)

    assert "ontology-0.1.0.yaml" in str(event)
    signed_in.user_id = STRANGER
    assert "does not exist" in str(await run(control, "download", run_id))


# ── New analysis ───────────────────────────────────────────────────────────


async def test_a_first_analysis_looks_for_types(dialog, runs, slug) -> None:
    await run(dialog.parent_state, "refresh")
    await run(dialog, "open_dialog")

    assert (dialog.is_open, dialog.kind) == (True, "types")
    assert dialog.offer.summary == "5 passages in 2 documents"

    events = await run(dialog, "start", {"goal": "Which pump runs?"})

    assert f"/p/{slug}/runs" in str(events)
    assert not dialog.is_open
    seen = await runs.look(EDITOR, slug)
    assert (seen.run.kind, seen.run.goal) == ("types", "Which pump runs?")


async def test_with_a_version_the_documents_are_read(
    dialog, runs, slug, worker
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    await run(dialog.parent_state, "refresh")
    await run(dialog, "open_dialog")
    assert dialog.kind == "read"

    await run(dialog, "toggle", 2)
    await run(dialog, "choose_passes", "2")
    await run(dialog, "start", {})

    run_ = (await runs.look(EDITOR, slug)).run
    assert (run_.kind, run_.documents, run_.passes) == ("read", [1], 2)


async def test_a_person_chooses_the_model(
    root, dialog, runs, projects, new_project
) -> None:
    cloud = await projects.create(
        EDITOR, new_project("Cloud", profile="cloud", customer_agreed=True)
    )
    _open(root, f"/p/{cloud}/runs")
    await run(dialog.parent_state, "refresh")
    await run(dialog, "open_dialog")
    assert (dialog.model, dialog.offer.receiver) == (
        HAIKU.spec.key,
        "The documents are sent to Anthropic.",
    )
    assert dialog.offer.cost.startswith("About $")

    await run(dialog, "choose_model", OWN.spec.key)
    assert dialog.offer.receiver == "The documents stay on your own computers."
    assert dialog.offer.cost == "This model costs nothing."
    await run(dialog, "start", {})

    assert (await runs.look(EDITOR, cloud)).run.model == "Own Gemma"


async def test_a_model_that_is_gone_meanwhile_is_refused(dialog, models) -> None:
    await run(dialog.parent_state, "refresh")
    await run(dialog, "open_dialog")
    [own] = await models.offered("local")
    await models.switch(own.id, is_active=False)
    await models.save(OWN.model_copy(update={"model": "qwen3:8b"}))

    assert not await run(dialog, "start", {})

    assert dialog.error.startswith("This model is no longer offered")


async def test_all_documents_or_none(dialog) -> None:
    await run(dialog.parent_state, "refresh")
    await run(dialog, "open_dialog")

    await run(dialog, "choose_all")
    assert dialog.offer.refusal.startswith("Choose at least one document")
    await run(dialog, "choose_all")
    assert dialog.offer.has_all


async def test_a_refused_start_keeps_the_dialog_open(dialog, runs, slug) -> None:
    await run(dialog.parent_state, "refresh")
    await run(dialog, "open_dialog")
    await runs.start(EDITOR, slug, TYPES)

    assert not await run(dialog, "start", {})

    assert dialog.is_open
    assert dialog.error.startswith("Another run is still active")


async def test_a_reader_gets_no_dialog(dialog, signed_in) -> None:
    signed_in.user_id = READER
    await run(dialog.parent_state, "refresh")

    events = await run(dialog, "open_dialog")

    assert not dialog.is_open
    assert events
