"""Workers take runs from the table, and nothing is paid twice."""

import asyncio
from collections.abc import Sequence
from datetime import timedelta
from decimal import Decimal

import pytest
from pydantic import BaseModel
from runewright.models import ModelError
from runewright_runs.backend.connection import Models
from runewright_runs.backend.control import Control, Gate, HaltedError
from runewright_runs.backend.jobs import Jobs
from runewright_runs.backend.models import (
    End,
    RunLostError,
    RunStatus,
    StopReason,
)
from runewright_runs.backend.queue import GIVEN_UP_AFTER
from runewright_runs.backend.repository import reading_repo, run_repo
from runewright_runs.backend.worker import RunWorker
from runewright_runs.configuration import RunsConfig

from tests.support.projects import EDITOR, OWNER, READER
from tests.support.runs import PRICE, READ, TYPES, StandIn


@pytest.fixture
async def drafted(runs, slug, worker, model) -> str:
    """A project with a first version of its ontology."""
    await runs.start(EDITOR, slug, TYPES)
    assert await worker().work()
    model.asked.clear()
    model.tasks.clear()
    return slug


async def _last(runs, slug):
    return (await runs.look(READER, slug)).run


# ── Who has a run ──────────────────────────────────────────────────────────


async def test_two_workers_never_take_the_same_run(runs, slug, queue) -> None:
    await runs.start(EDITOR, slug, TYPES)

    assert await queue.take("one")
    assert await queue.take("two") is None


async def test_the_slower_of_two_workers_gets_nothing(
    runs, slug, database, clock
) -> None:
    """Both have seen the run before one of them takes it."""
    await runs.start(EDITOR, slug, TYPES)
    before = clock() - GIVEN_UP_AFTER
    async with database() as session:
        seen_by_both = await run_repo.find_next(session, before)
        assert seen_by_both is not None

        claims = [
            await run_repo.claim(
                session, seen_by_both, name, now=clock(), given_up_before=before
            )
            for name in ("one", "two")
        ]

    assert claims == [True, False]


async def test_a_stopped_worker_is_replaced(runs, slug, queue, clock) -> None:
    await runs.start(EDITOR, slug, TYPES)
    job = await queue.take("one")

    clock.time += GIVEN_UP_AFTER - timedelta(seconds=1)
    assert await queue.take("two") is None

    clock.forward(2)
    assert await queue.take("two") == job


async def test_a_worker_that_reports_keeps_its_run(runs, slug, queue, clock) -> None:
    await runs.start(EDITOR, slug, TYPES)
    job = await queue.take("one")

    for _ in range(3):
        clock.time += GIVEN_UP_AFTER - timedelta(seconds=1)
        await queue.report(job.id, "one", spent=0, seconds=0)

    assert await queue.take("two") is None


async def test_a_replaced_worker_writes_nothing_more(runs, slug, queue, clock) -> None:
    await runs.start(EDITOR, slug, TYPES)
    job = await queue.take("one")
    clock.time += GIVEN_UP_AFTER * 2
    await queue.take("two")

    with pytest.raises(RunLostError):
        await queue.report(job.id, "one", spent=99, seconds=0)

    assert (await _last(runs, slug)).spent == 0


async def test_nothing_waits(worker) -> None:
    assert not await worker().work()


# ── Drafting types ─────────────────────────────────────────────────────────


async def test_a_run_drafts_a_version(runs, slug, worker) -> None:
    await runs.start(EDITOR, slug, TYPES)

    assert await worker().work()

    run = await _last(runs, slug)
    assert run.status == RunStatus.FINISHED
    assert run.version == "0.1.0"
    assert (run.types_drafted, run.relations_drafted) == (2, 1)
    assert (run.done, run.total) == (5, 5)
    assert run.things == 10
    assert run.spent > 0


async def test_each_draft_gets_the_next_number(drafted, runs, worker) -> None:
    await runs.start(EDITOR, drafted, TYPES)
    await worker().work()

    assert (await _last(runs, drafted)).version == "0.2.0"


async def test_the_model_sees_what_the_person_wants_to_know(
    runs, slug, worker, model
) -> None:
    goal = "Who repairs the pumps?\n\n  How old are they?  "
    await runs.start(EDITOR, slug, TYPES.model_copy(update={"goal": goal}))

    await worker().work()

    asked = "\n".join(model.asked)
    assert "Which machines stand in room 1?" in asked
    assert "Who repairs the pumps?" in asked
    assert "How old are they?" in asked


async def test_a_note_names_a_question_by_its_words(runs, slug, worker) -> None:
    """Nobody knows which question has the number 2."""
    goal = "Who repairs the pumps?"
    await runs.start(EDITOR, slug, TYPES.model_copy(update={"goal": goal}))

    await worker().work()

    notes = (await _last(runs, slug)).notes
    assert f"“{goal}”: no path through the graph" in notes
    assert not [note for note in notes if note.startswith("q")]


async def test_a_run_without_anything_to_find_says_so(
    runs, slug, worker, documents
) -> None:
    await runs.start(EDITOR, slug, TYPES)
    documents.records.clear()

    await worker().work()

    run = await _last(runs, slug)
    assert (run.status, run.reason) == (RunStatus.STOPPED, StopReason.NOTHING)
    assert not run.is_active, "it cannot go on, so the next run can start"


# ── Reading the documents ──────────────────────────────────────────────────


async def test_a_run_reads_each_passage_and_measures(drafted, runs, worker) -> None:
    await runs.start(EDITOR, drafted, READ)

    await worker().work()

    run = await _last(runs, drafted)
    assert run.status == RunStatus.FINISHED
    assert run.version == "0.1.0"
    assert (run.done, run.total, run.things, run.relations) == (5, 5, 10, 5)
    assert run.spent == pytest.approx(5 * float(PRICE))
    values = {each.code: each.value for each in run.measures}
    assert values["allowed_relations"] == 1
    assert run.glimpse.relation == "Pump stands in Room"


async def test_only_the_chosen_documents_are_read(drafted, runs, worker) -> None:
    await runs.start(EDITOR, drafted, READ.model_copy(update={"documents": [2]}))

    await worker().work()

    assert (await _last(runs, drafted)).total == 2


async def test_two_passes_ask_twice(drafted, runs, worker, model) -> None:
    await runs.start(EDITOR, drafted, READ.model_copy(update={"passes": 2}))

    await worker().work()

    assert len(model.asked) == 10


async def test_several_passages_can_be_read_at_once(drafted, runs, worker) -> None:
    await runs.start(EDITOR, drafted, READ)

    await worker(at_once=4).work()

    run = await _last(runs, drafted)
    assert (run.done, run.things, run.relations) == (5, 10, 5)


async def test_a_passage_without_a_valid_answer_is_counted(
    drafted, runs, worker, model, monkeypatch
) -> None:
    async def says_nothing(*_: object) -> None:
        return None

    monkeypatch.setattr(model, "ask", says_nothing)
    await runs.start(EDITOR, drafted, READ)

    await worker().work()

    run = await _last(runs, drafted)
    assert (run.status, run.done, run.failed) == (RunStatus.FINISHED, 5, 5)


# ── Stopping and going on ──────────────────────────────────────────────────


async def test_the_cost_limit_stops_a_run_after_the_current_page(
    drafted, runs, worker, model
) -> None:
    run_id = await runs.start(EDITOR, drafted, READ)
    await runs.set_limit(EDITOR, drafted, run_id, 0.03)

    await worker().work()

    # The second answer goes over the limit. It is paid, so it is kept.
    run = await _last(runs, drafted)
    assert (run.status, run.reason) == (RunStatus.STOPPED, StopReason.LIMIT)
    assert (run.done, run.things) == (2, 4)
    assert run.spent == pytest.approx(0.04)
    assert len(model.asked) == 2


async def test_a_higher_limit_goes_on_and_pays_nothing_twice(
    drafted, runs, worker, model
) -> None:
    run_id = await runs.start(EDITOR, drafted, READ)
    await runs.set_limit(EDITOR, drafted, run_id, 0.03)
    await worker().work()

    await runs.set_limit(EDITOR, drafted, run_id, 1)
    await worker("two").work()

    run = await _last(runs, drafted)
    assert (run.status, run.done, run.things) == (RunStatus.FINISHED, 5, 10)
    assert run.spent == pytest.approx(5 * float(PRICE))
    assert len(model.asked) == len(set(model.asked)) == 5


async def test_a_lower_limit_stops_a_run_that_works(
    drafted, runs, worker, model
) -> None:
    run_id = await runs.start(EDITOR, drafted, READ)
    ask = model.ask

    async def slowly(*args: object) -> object:
        if len(model.asked) == 2:
            await runs.set_limit(EDITOR, drafted, run_id, 0.05)
            await asyncio.sleep(0.05)
        return await ask(*args)

    model.ask = slowly
    await worker(report_seconds=0.01).work()

    run = await _last(runs, drafted)
    assert (run.reason, run.done) == (StopReason.LIMIT, 3)


async def test_the_limit_also_stops_a_draft(runs, slug, worker, model) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await runs.set_limit(EDITOR, slug, run_id, 0.05)

    await worker(at_once=2).work()

    run = await _last(runs, slug)
    assert (run.status, run.reason) == (RunStatus.STOPPED, StopReason.LIMIT)
    # One more call can be open when the limit is reached.
    assert 3 <= len(model.asked) <= 4
    assert run.spent == pytest.approx(len(model.asked) * float(PRICE))


async def test_a_person_can_pause_a_run_that_works(
    drafted, runs, worker, model
) -> None:
    run_id = await runs.start(EDITOR, drafted, READ)
    paused = asyncio.Event()

    async def pause() -> None:
        await runs.pause(EDITOR, drafted, run_id)
        paused.set()

    ask = model.ask

    async def slowly(*args: object) -> object:
        if len(model.asked) == 1:
            await pause()
            await asyncio.sleep(0.05)
        return await ask(*args)

    model.ask = slowly
    await worker(report_seconds=0.01).work()

    run = await _last(runs, drafted)
    assert run.status == RunStatus.PAUSED
    assert run.halted_by == "Lena K."
    assert run.done == 2

    model.ask = ask
    await runs.resume(EDITOR, drafted, run_id)
    await worker("two").work()

    run = await _last(runs, drafted)
    assert (run.status, run.done, run.halted_by) == (RunStatus.FINISHED, 5, "")


async def test_a_run_goes_on_after_the_server_was_stopped(
    drafted, runs, worker, model, clock
) -> None:
    """The first worker dies without a word while it reads the third passage."""
    await runs.start(EDITOR, drafted, READ)

    class PowerOffError(BaseException):
        """Nothing in the program can handle this."""

    def die(call: int) -> None:
        if call == 3:
            raise PowerOffError

    model.before_answer = die
    with pytest.RaisesGroup(PowerOffError):
        await worker().work()
    assert (await _last(runs, drafted)).status == RunStatus.RUNNING

    model.before_answer = lambda _: None
    model.asked.clear()
    clock.time += GIVEN_UP_AFTER * 2
    await worker("two").work()

    run = await _last(runs, drafted)
    assert (run.status, run.done, run.things) == (RunStatus.FINISHED, 5, 10)
    assert len(model.asked) == 3


async def test_a_worker_that_is_asked_to_stop_gives_its_run_back(
    drafted, runs, worker, model
) -> None:
    await runs.start(EDITOR, drafted, READ)
    leaving: RunWorker = worker()
    model.before_answer = lambda call: leaving.leave() if call == 2 else None

    async with asyncio.timeout(5):
        await leaving.run(every=0.01)

    run = await _last(runs, drafted)
    assert (run.status, run.done) == (RunStatus.WAITING, 2)
    # Nobody has to wait until the first worker is given up.
    assert await worker("two").work()
    assert (await _last(runs, drafted)).status == RunStatus.FINISHED


async def test_what_a_person_wants_counts_more_than_a_worker_that_leaves(
    runs, slug, queue
) -> None:
    """Else the next worker would go on and cost money."""
    run_id = await runs.start(EDITOR, slug, TYPES)
    for action, status in (
        (runs.pause, RunStatus.PAUSED),
        (runs.end, RunStatus.ENDED),
    ):
        await queue.take("one")
        await action(EDITOR, slug, run_id)

        end = End(status=RunStatus.WAITING)
        await queue.close(run_id, "one", end, "", spent=0, seconds=0)

        run = await _last(runs, slug)
        assert (run.status, run.wish) == (status, "")
        if run.is_active:
            await runs.resume(EDITOR, slug, run_id)

    assert run.ended_at


@pytest.mark.parametrize("reason", [StopReason.LIMIT, StopReason.MODEL])
async def test_a_person_can_end_a_run_that_has_to_stop_anyway(
    runs, slug, queue, reason
) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await queue.take("one")
    await runs.end(EDITOR, slug, run_id)

    end = End(status=RunStatus.STOPPED, reason=reason)
    await queue.close(run_id, "one", end, "", spent=9, seconds=0)

    assert (await _last(runs, slug)).status == RunStatus.ENDED


@pytest.mark.parametrize(
    ("limit", "status"), [(10, RunStatus.WAITING), (5.01, RunStatus.STOPPED)]
)
async def test_a_limit_that_was_raised_while_the_run_stops_lets_it_go_on(
    runs, slug, queue, limit, status
) -> None:
    run_id = await runs.start(EDITOR, slug, TYPES)
    await queue.take("one")
    await runs.set_limit(EDITOR, slug, run_id, limit)

    end = End(status=RunStatus.STOPPED, reason=StopReason.LIMIT)
    await queue.close(run_id, "one", end, "", spent=5.02, seconds=0)

    run = await _last(runs, slug)
    assert run.status == status
    assert bool(run.reason) == (status == RunStatus.STOPPED)


async def test_a_worker_that_leaves_while_it_takes_a_run_gives_it_back(  # noqa: PLR0917
    drafted, runs, worker, model, queue, monkeypatch
) -> None:
    await runs.start(EDITOR, drafted, READ)
    leaving: RunWorker = worker()
    take = queue.take

    async def slowly(name: str) -> object:
        job = await take(name)
        leaving.leave()
        return job

    monkeypatch.setattr(queue, "take", slowly)
    await leaving.run(every=0.01)

    assert (await _last(runs, drafted)).status == RunStatus.WAITING
    assert not model.asked


async def test_a_worker_waits_for_a_database_that_is_away(
    worker, queue, monkeypatch, caplog
) -> None:
    waiting: RunWorker = worker()
    asked = 0

    async def take(_: str) -> None:
        nonlocal asked
        asked += 1
        if asked == 5:
            waiting.leave()
        raise ConnectionError

    monkeypatch.setattr(queue, "take", take)
    async with asyncio.timeout(5):
        await waiting.run(every=0.001)

    assert caplog.text.count("ConnectionError") == 1, "one line, not one every second"


async def test_a_model_that_refuses_stops_the_run(drafted, runs, worker, model) -> None:
    await runs.start(EDITOR, drafted, READ)

    def refuse(call: int) -> None:
        if call == 3:
            raise ModelError("stand-in: HTTP 400: Your credit is too low.")

    model.before_answer = refuse
    await worker().work()

    run = await _last(runs, drafted)
    assert (run.status, run.reason, run.done) == (
        RunStatus.STOPPED,
        StopReason.MODEL,
        2,
    )
    assert run.problem == "stand-in: HTTP 400: Your credit is too low."


async def test_a_model_that_is_gone_stops_the_run(  # noqa: PLR0917
    drafted, runs, queue, documents, models, tmp_path
) -> None:
    """An administrator can take it away while the run waits."""
    await runs.start(EDITOR, drafted, READ)
    for each in await models.all():
        await models.delete(each.id)

    jobs = Jobs(queue, documents, Models(models, RunsConfig(folder=tmp_path)))
    await RunWorker(queue, jobs, "one").work()

    run = await _last(runs, drafted)
    assert (run.status, run.reason) == (RunStatus.STOPPED, StopReason.MODEL)
    assert run.problem.startswith("gemma3:12b is no longer offered.")


async def test_an_error_of_our_own_stops_the_run_and_quotes_nothing(
    drafted, runs, worker, model, caplog
) -> None:
    await runs.start(EDITOR, drafted, READ)

    def fail(_: int) -> None:
        raise ValueError("Pump P-1 stands in room R-1.")

    model.before_answer = fail
    await worker().work()

    run = await _last(runs, drafted)
    assert (run.status, run.reason) == (RunStatus.STOPPED, StopReason.ERROR)
    assert "ValueError" in caplog.text
    assert "Pump P-1" not in caplog.text + run.problem


async def test_the_open_calls_end_before_a_draft_stops() -> None:
    """They are paid, so their answers must not get lost."""

    class Slow(StandIn):
        ended = 0

        async def ask[T: BaseModel](  # noqa: PLR0917 - the signature of a model
            self,
            instructions: str,
            text: str,
            output_type: type[T],
            run: int,
            earlier: Sequence[tuple[BaseModel, str]] = (),
        ) -> T | None:
            await asyncio.sleep(0.01)
            self.ended += 1
            return None

    control, slow = Control(0, 1), Slow()
    gate = Gate(slow, control)
    first = asyncio.create_task(gate.ask("", "", BaseModel, 0))
    await asyncio.sleep(0)

    control.pay(Decimal(1))
    with pytest.raises(HaltedError):
        await gate.ask("", "", BaseModel, 0)

    assert slow.ended == 1
    await first


async def test_nothing_is_stored_about_a_document_that_was_deleted(
    drafted, runs, worker, model, database
) -> None:
    run_id = await runs.start(EDITOR, drafted, READ)

    ask = model.ask

    async def deleted_meanwhile(*args: object) -> object:
        if not model.asked:
            async with database() as session:
                await runs.forget_document(session, 1)
        return await ask(*args)

    model.ask = deleted_meanwhile
    await worker().work()

    async with database() as session:
        rows = await reading_repo.find_by_run(session, run_id)
    assert {row.document_id for row in rows} == {2}
    run = await _last(runs, drafted)
    assert (run.status, run.done, run.things) == (RunStatus.FINISHED, 5, 4)


async def test_a_draft_shows_nothing_of_a_document_that_was_deleted(
    runs, slug, worker, model, database
) -> None:
    await runs.start(EDITOR, slug, TYPES)

    ask = model.ask

    async def deleted_meanwhile(*args: object) -> object:
        if not model.asked:
            async with database() as session:
                for document in (1, 2):
                    await runs.forget_document(session, document)
        return await ask(*args)

    model.ask = deleted_meanwhile
    await worker().work()

    run = await _last(runs, slug)
    assert (run.done, run.glimpse) == (5, None)


async def test_the_progress_forgets_a_deleted_document_too(
    drafted, runs, worker, model, database
) -> None:
    run_id = await runs.start(EDITOR, drafted, READ)
    leaving: RunWorker = worker()
    model.before_answer = lambda call: leaving.leave() if call == 2 else None
    await leaving.run(every=0.01)

    async with database() as session:
        await runs.forget_document(session, 1)
    model.before_answer = lambda _: None
    await worker("two").work()

    run = await _last(runs, drafted)
    assert run.id == run_id
    assert (run.status, run.done, run.total) == (RunStatus.FINISHED, 2, 2)


# ── What a document describes ──────────────────────────────────────────────


async def test_a_new_document_with_an_old_name_has_its_own_subject(
    drafted, runs, worker, model, documents
) -> None:
    documents.listed[0] = documents.listed[0].model_copy(
        update={"id": 9, "subject": "Valve V-1"}
    )
    only_new = READ.model_copy(update={"documents": [9]})
    await runs.start(EDITOR, drafted, only_new)

    await worker().work()

    assert len(model.tasks) == 3
    assert all('"Valve V-1"' in task for task in model.tasks)


async def test_the_subject_of_a_person_wins_over_the_one_of_the_draft(
    drafted, runs, worker, model, documents
) -> None:
    documents.listed[0] = documents.listed[0].model_copy(
        update={"subject": "Pump P-2", "is_subject_confirmed": True}
    )
    await runs.start(EDITOR, drafted, READ.model_copy(update={"documents": [1]}))

    await worker().work()

    assert len(model.tasks) == 3
    assert all('"Pump P-2"' in task for task in model.tasks)


async def test_a_deleted_project_leaves_no_answers(  # noqa: PLR0917
    drafted, runs, worker, model, projects, forgotten
) -> None:
    """The worker writes one more answer after the project is gone."""
    await runs.start(EDITOR, drafted, READ)
    ask = model.ask

    async def deleted_meanwhile(*args: object) -> object:
        if not model.asked:
            await projects.delete(OWNER, drafted, "Pump station")
        return await ask(*args)

    model.ask = deleted_meanwhile
    await worker().work()

    assert forgotten == [1]


async def test_ending_at_once_frees_a_worker_that_waits_for_the_model(
    drafted, runs, worker, model
) -> None:
    """A model on an own computer can need half an hour for one answer."""
    run_id = await runs.start(EDITOR, drafted, READ)

    async def never_answers(*_: object) -> None:
        await runs.end(EDITOR, drafted, run_id)
        await runs.end(EDITOR, drafted, run_id)
        await asyncio.Event().wait()

    model.ask = never_answers
    async with asyncio.timeout(5):
        assert await worker(report_seconds=0.01).work()

    assert (await _last(runs, drafted)).status == RunStatus.ENDED


async def test_a_run_that_is_deleted_ends_the_work(
    drafted, runs, worker, model, database
) -> None:
    """This happens when somebody deletes the project."""
    run_id = await runs.start(EDITOR, drafted, READ)
    ask = model.ask

    async def deleted_meanwhile(*args: object) -> object:
        async with database() as session:
            await run_repo.delete_by_id(session, run_id)
        return await ask(*args)

    model.ask = deleted_meanwhile
    await worker().work()

    assert len(model.asked) == 1
    assert (await _last(runs, drafted)).id != run_id
