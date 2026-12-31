"""What a person can do with runs."""

import pytest
from pydantic import ValidationError
from runewright_projects import ProjectNotFoundError
from runewright_runs.backend.entities import RunReadingEntity
from runewright_runs.backend.models import (
    NewRun,
    Refusal,
    RunKind,
    RunNotFoundError,
    RunRefusedError,
    RunStatus,
    Source,
)
from runewright_runs.backend.repository import reading_repo, run_repo

from tests.support.projects import EDITOR, OWNER, READER, STRANGER
from tests.support.runs import HAIKU, OWN, READ, TYPES


async def test_an_editor_starts_a_run_and_everybody_sees_it(runs, slug) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)

    seen = await runs.look(READER, slug)

    assert (seen.run.id, seen.run.status) == (run_id, RunStatus.WAITING)
    assert seen.run.started_by == "Lena K."
    assert seen.run.cost_limit == 5
    assert not seen.can_edit
    assert (await runs.look(OWNER, slug)).can_edit


@pytest.mark.parametrize("user", [READER, STRANGER])
async def test_a_reader_can_change_nothing(runs, slug, user) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)

    for change in (
        runs.start(user, slug, TYPES),
        runs.pause(user, slug, run_id),
        runs.resume(user, slug, run_id),
        runs.end(user, slug, run_id),
        runs.set_limit(user, slug, run_id, 9),
        runs.options(user, slug),
    ):
        with pytest.raises(ProjectNotFoundError):
            await change


async def test_a_stranger_sees_nothing(runs, slug) -> None:
    await runs.start(EDITOR, slug, TYPES)

    for question in (
        runs.look(STRANGER, slug),
        runs.earlier(STRANGER, slug),
        runs.ontology(STRANGER, slug, 1),
    ):
        with pytest.raises(ProjectNotFoundError):
            await question


async def test_a_run_of_another_project_is_not_found(
    runs, slug, projects, new_project
) -> None:
    other = await projects.create(EDITOR, new_project("Another one"))
    run_id = await runs.start(EDITOR, other, TYPES)

    for question in (
        runs.look(EDITOR, slug, run_id),
        runs.pause(EDITOR, slug, run_id),
        runs.ontology(EDITOR, slug, run_id),
    ):
        with pytest.raises(RunNotFoundError):
            await question


async def _refusal(change) -> Refusal:
    with pytest.raises(RunRefusedError) as caught:
        await change
    return caught.value.reason


async def test_a_project_has_one_run_at_a_time(runs, slug) -> None:
    await runs.start(EDITOR, slug, TYPES)

    assert await _refusal(runs.start(OWNER, slug, TYPES)) == Refusal.ALREADY_RUNS


async def test_the_table_refuses_a_second_active_run(runs, slug, monkeypatch) -> None:
    """Two people can press "Start" at the same moment."""
    from runewright_runs.backend import services  # noqa: PLC0415

    async def nobody_yet(*_: object) -> None:
        return None

    await runs.start(EDITOR, slug, TYPES)
    monkeypatch.setattr(services.run_repo, "find_active", nobody_yet)

    assert await _refusal(runs.start(OWNER, slug, TYPES)) == Refusal.ALREADY_RUNS


async def test_reading_needs_a_version(runs, slug) -> None:
    assert await _refusal(runs.start(EDITOR, slug, READ)) == Refusal.NO_VERSION


async def test_a_run_needs_a_document_with_text(runs, slug) -> None:
    """Document 3 is a picture, and document 9 belongs to nobody here."""
    for id_ in (3, 9):
        new = TYPES.model_copy(update={"documents": [id_]})
        assert await _refusal(runs.start(EDITOR, slug, new)) == Refusal.NO_DOCUMENTS


async def test_no_model_reads_the_rows_of_a_table(runs, slug, documents) -> None:
    """A draft looks at the columns of a table, but a reading would have nothing."""
    documents.listed.append(Source(id=4, name="parts.csv", tables=1))
    new = READ.model_copy(update={"documents": [4]})

    assert await _refusal(runs.start(EDITOR, slug, new)) == Refusal.NO_DOCUMENTS
    await runs.start(EDITOR, slug, new.model_copy(update={"kind": RunKind.TYPES}))


# ── The model ─────────────────────────────────────────────────────────────


async def test_a_run_keeps_the_model_that_was_chosen(
    runs, projects, new_project, queue
) -> None:
    cloud = await projects.create(
        EDITOR, new_project("Cloud", profile="cloud", customer_agreed=True)
    )
    offered = (await runs.options(EDITOR, cloud)).models
    assert [each.title for each in offered] == ["Haiku 5.5", "Own Gemma"]

    await runs.start(EDITOR, cloud, TYPES.model_copy(update={"model": HAIKU.spec.key}))

    assert (await runs.look(EDITOR, cloud)).run.model == "Haiku 5.5"
    job = await queue.take("one")
    assert (job.model, job.profile) == (HAIKU.spec.key, "cloud")


async def test_a_local_project_only_gets_models_of_its_own(runs, slug) -> None:
    offered = (await runs.options(EDITOR, slug)).models
    assert [each.title for each in offered] == ["Own Gemma"]

    # Somebody can send another choice than the dialog has.
    new = TYPES.model_copy(update={"model": HAIKU.spec.key})
    assert await _refusal(runs.start(EDITOR, slug, new)) == Refusal.MODEL_GONE


async def test_a_run_needs_a_model(runs, slug, models) -> None:
    for each in await models.all():
        await models.delete(each.id)

    assert (await runs.options(EDITOR, slug)).model == ""
    assert await _refusal(runs.start(EDITOR, slug, TYPES)) == Refusal.NO_MODEL


async def test_the_dialog_begins_with_the_last_model(
    runs, models, projects, new_project
) -> None:
    cloud = await projects.create(
        EDITOR, new_project("Cloud", profile="cloud", customer_agreed=True)
    )
    assert (await runs.options(EDITOR, cloud)).model == HAIKU.spec.key

    run_id = await runs.start(EDITOR, cloud, TYPES)
    await runs.end(EDITOR, cloud, run_id)
    assert (await runs.options(EDITOR, cloud)).model == OWN.spec.key

    [own] = [each for each in await models.all() if not each.receiver]
    await models.switch(own.id, is_active=False)
    assert (await runs.options(EDITOR, cloud)).model == HAIKU.spec.key


async def test_a_run_still_names_a_model_that_was_deleted(runs, slug, models) -> None:
    await runs.start(EDITOR, slug, TYPES)
    assert (await runs.look(READER, slug)).run.model == "Own Gemma"

    for each in await models.all():
        await models.delete(each.id)

    assert (await runs.look(READER, slug)).run.model == "gemma3:12b"


def test_more_than_two_passes_are_refused() -> None:
    with pytest.raises(ValidationError):
        NewRun(kind=RunKind.READ, documents=[1], model="any", passes=3)


async def test_a_waiting_run_is_paused_at_once(runs, slug, worker) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)

    await runs.pause(OWNER, slug, run_id)

    run = (await runs.look(READER, slug)).run
    assert (run.status, run.halted_by) == (RunStatus.PAUSED, "Jo F.")
    assert not await worker().work()


async def test_only_what_fits_the_state_is_done(runs, slug) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)

    assert await _refusal(runs.resume(EDITOR, slug, run_id)) == Refusal.TOO_LATE
    await runs.end(EDITOR, slug, run_id)

    for change in (
        runs.pause(EDITOR, slug, run_id),
        runs.resume(EDITOR, slug, run_id),
        runs.end(EDITOR, slug, run_id),
        runs.set_limit(EDITOR, slug, run_id, 9),
    ):
        assert await _refusal(change) == Refusal.TOO_LATE


async def test_the_limit_must_be_higher_than_the_cost(runs, slug, worker) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await runs.set_limit(EDITOR, slug, run_id, 0.05)
    await worker().work()

    for limit in (0.05, 0, -1, float("nan"), float("inf")):
        change = runs.set_limit(EDITOR, slug, run_id, limit)
        assert await _refusal(change) == Refusal.LIMIT_TOO_LOW


async def test_stopping_keeps_and_measures_what_was_read(runs, slug, worker) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    run_id = await runs.start(EDITOR, slug, READ)
    await runs.set_limit(EDITOR, slug, run_id, 0.03)
    await worker().work()

    await runs.end(EDITOR, slug, run_id)

    run = (await runs.look(READER, slug)).run
    assert (run.status, run.done) == (RunStatus.ENDED, 2)
    assert run.ended_at
    assert {each.code: each.value for each in run.measures}["allowed_relations"] == 1
    # The next run can start.
    await runs.start(EDITOR, slug, READ)


@pytest.fixture
async def taken(runs, slug, queue, clock) -> int:
    """A run that a worker has just taken."""
    run_id = await runs.start(EDITOR, slug, TYPES)
    # The table writes its own time, so the clock of the test starts later.
    clock.time = (await runs.look(READER, slug)).run.created
    await queue.take("one")
    return run_id


async def test_a_run_with_a_worker_stops_after_the_open_passages(
    runs, slug, taken
) -> None:
    await runs.end(EDITOR, slug, taken)

    run = (await runs.look(READER, slug)).run
    assert (run.status, run.wish) == (RunStatus.RUNNING, "end")


async def test_a_run_of_a_stopped_worker_ends_at_once(runs, slug, taken, clock) -> None:
    clock.forward(60)

    await runs.end(EDITOR, slug, taken)

    run = (await runs.look(READER, slug)).run
    assert (run.status, run.wish, bool(run.ended_at)) == (RunStatus.ENDED, "", True)
    await runs.start(EDITOR, slug, TYPES)


@pytest.mark.parametrize("change", ["pause", "end"])
async def test_a_run_that_waits_for_its_passages_can_be_ended_at_once(
    runs, slug, taken, change
) -> None:
    await getattr(runs, change)(EDITOR, slug, taken)

    await runs.end(EDITOR, slug, taken)

    run = (await runs.look(READER, slug)).run
    assert (run.status, run.wish) == (RunStatus.ENDED, "")


async def test_an_old_run_is_deleted_with_what_it_found(
    runs, slug, worker, database
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    run_id = await runs.start(EDITOR, slug, READ)
    await worker().work()

    await runs.delete(EDITOR, slug, run_id)

    assert [run.kind for run in await runs.earlier(READER, slug)] == ["types"]
    async with database() as session:
        assert not await reading_repo.find_by_run(session, run_id)


async def test_an_active_run_is_not_deleted(runs, slug) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)

    assert await _refusal(runs.delete(EDITOR, slug, run_id)) == Refusal.TOO_LATE


async def test_only_an_editor_deletes_a_run_of_the_project(
    runs, slug, projects, new_project
) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await runs.end(EDITOR, slug, run_id)
    other = await projects.create(EDITOR, new_project("Another one"))

    with pytest.raises(ProjectNotFoundError):
        await runs.delete(READER, slug, run_id)
    with pytest.raises(RunNotFoundError):
        await runs.delete(EDITOR, other, run_id)

    assert await runs.earlier(READER, slug)


async def test_a_deleted_draft_does_not_give_its_number_away(
    runs, slug, worker
) -> None:
    first = await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()

    await runs.delete(EDITOR, slug, first)
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()

    assert (await runs.look(READER, slug)).run.version == "0.3.0"


async def test_the_last_finished_run_is_the_one_to_compare(runs, slug, worker) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    assert (await runs.look(READER, slug)).measured is None
    first = await runs.start(EDITOR, slug, READ)
    await worker().work()
    await runs.start(EDITOR, slug, READ)

    seen = await runs.look(READER, slug)

    assert seen.measured.id == first
    assert seen.drafted.version == "0.1.0"
    assert [run.id for run in await runs.earlier(READER, slug)] == [3, 2, 1]
    assert (await runs.look(READER, slug, first)).run.id == first


async def test_the_options_of_a_new_run(runs, slug, worker) -> None:
    options = await runs.options(EDITOR, slug)
    assert [each.name for each in options.sources] == [
        "manual.pdf",
        "list.pdf",
        "plan.png",
    ]
    assert (options.model, options.version) == (OWN.spec.key, "")

    await runs.start(EDITOR, slug, TYPES)
    await worker().work()

    assert (await runs.options(EDITOR, slug)).version == "0.1.0"


async def test_the_draft_can_be_downloaded(runs, slug, worker) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    with pytest.raises(RunNotFoundError):
        await runs.ontology(READER, slug, run_id)
    await worker().work()

    ontology = await runs.ontology(READER, slug, run_id)

    assert ontology.version == "0.1.0"
    assert ontology.id == slug


async def test_a_run_that_nobody_takes_is_noticed(runs, slug, clock, queue) -> None:
    await runs.start(EDITOR, slug, TYPES)
    # The table writes its own time, so the clock of the test starts later.
    clock.time = (await runs.look(READER, slug)).run.created
    assert not (await runs.look(READER, slug)).run.is_left_alone

    clock.forward(60)
    assert (await runs.look(READER, slug)).run.is_left_alone

    await queue.take("one")
    assert not (await runs.look(READER, slug)).run.is_left_alone


async def test_a_deleted_document_takes_its_readings_along(
    runs, slug, worker, database
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    await worker().work()
    run_id = await runs.start(EDITOR, slug, READ)
    await worker().work()

    async with database() as session:
        await runs.forget_document(session, 2)
    async with database() as session:
        left = await reading_repo.find_by_run(session, run_id)

    assert {each.document_id for each in left} == {1}
    # The sentence that was shown last came from this document.
    assert (await runs.look(READER, slug)).run.glimpse is None


async def test_a_reading_that_a_worker_stores_at_the_last_moment_goes_too(  # noqa: PLR0917
    runs, slug, taken, database, monkeypatch
) -> None:
    """A worker can write until the run is locked."""
    forget = run_repo.forget_document

    async def wait_for_the_worker(session, document_id: int) -> None:
        session.add(RunReadingEntity(run_id=taken, document_id=2, record="late"))
        await session.flush()
        await forget(session, document_id)

    monkeypatch.setattr(run_repo, "forget_document", wait_for_the_worker)
    async with database() as session:
        await runs.forget_document(session, 2)

    async with database() as session:
        assert not await reading_repo.find_by_run(session, taken)
