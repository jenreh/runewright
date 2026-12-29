"""What the page and the dock say about a run."""

from datetime import UTC, datetime, timedelta

import pytest
from runewright.testing import Measure
from runewright_runs.backend.models import (
    Glimpse,
    Run,
    RunKind,
    RunStatus,
    Snapshot,
    Source,
    StopReason,
    Wish,
)
from runewright_runs.backend.overview import (
    Page,
    dock,
    history,
    limits,
    page,
    steps,
)

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)

DOCUMENTS = [
    Source(id=1, name="manual.pdf", pages=20, passages=60, tables=4, figures=2),
    Source(id=2, name="list.csv", pages=1, tables=1),
]
MEASURES = [
    Measure(code="same_type", label="", value=0.983, limit=0.95),
    Measure(code="split_things", label="", value=1.2, limit=1.05, at_least=False),
    Measure(code="exact_quotes", label="", value=None, limit=0.98),
]


def _run(**values: object) -> Run:
    return Run.model_validate(
        {
            "id": 7,
            "kind": RunKind.READ,
            "status": RunStatus.RUNNING,
            "started_by": "Lena K.",
            "created": NOW - timedelta(minutes=4),
            "model": "Haiku 5.5",
            "version": "0.2.0",
            "documents": [1],
            "done": 40,
            "total": 60,
            "things": 120,
            "relations": 30,
            "spent": 0.2,
            "cost_limit": 5,
            "seconds": 240,
            "glimpse": Glimpse(document="Pump manual", document_id=1, page=26),
            **values,
        }
    )


def _drafted(**values: object) -> Run:
    return _run(
        id=3,
        kind=RunKind.TYPES,
        status=RunStatus.FINISHED,
        ended_at=NOW - timedelta(hours=1),
        done=60,
        types_drafted=12,
        relations_drafted=17,
        **values,
    )


def _seen(last: Run | None = None, /, **values: object) -> Snapshot:
    known = {"last": last, "run": last, "sources": DOCUMENTS, "can_edit": True}
    return Snapshot.model_validate(known | values)


# ── Page ───────────────────────────────────────────────────────────────────


def _page(seen: Snapshot, now: datetime) -> Page:
    """Return the page about a run that is open, so there is one."""
    shown = page(seen, now)
    assert shown is not None
    return shown


def test_a_run_says_who_started_it_and_how_long_it_takes() -> None:
    shown = _page(_seen(_run()), NOW)

    assert shown.title == "Testing version 0.2.0"
    assert shown.about == (
        "Started by Lena K. 4 minutes ago with Haiku 5.5. "
        "About 2 minutes and $0.10 to go. The limit is $5.00."
    )
    assert (shown.head, shown.source) == ("Reading now", "Pump manual, page 26")
    assert (shown.things, shown.relations, shown.spent) == ("120", "30", "$0.20")


def test_a_new_run_guesses_nothing() -> None:
    assert "to go" not in _page(_seen(_run(done=2)), NOW).about


def test_the_last_passages_need_less_than_a_minute() -> None:
    about = _page(_seen(_run(done=55)), NOW).about

    assert "Less than a minute and $0.02 to go." in about


def test_the_time_of_a_draft_is_only_known_for_its_passages() -> None:
    run = _run(kind=RunKind.TYPES, version="")
    shown = _page(_seen(run), NOW)

    assert shown.title == "Looking for new types"
    assert "About 2 minutes and $0.10 for the other passages." in shown.about


def test_a_finished_run_says_what_it_needed() -> None:
    shown = _page(_seen(_drafted()), NOW)

    assert shown.title == "Version 0.2.0 is drafted"
    assert "It took 4 minutes and cost $0.20." in shown.about
    assert "limit" not in shown.about
    assert shown.head == "Read last"


@pytest.mark.parametrize(
    ("values", "actions"),
    [
        ({}, "pause end limit"),
        ({"wish": Wish.PAUSE}, "end limit"),
        ({"wish": Wish.END}, "end limit"),
        ({"is_left_alone": True}, "end"),
        ({"is_left_alone": True, "wish": Wish.PAUSE}, "end"),
        ({"status": RunStatus.WAITING}, "pause end limit"),
        ({"status": RunStatus.PAUSED}, "resume end limit"),
        ({"status": RunStatus.STOPPED, "reason": StopReason.LIMIT}, "end raise"),
        ({"status": RunStatus.STOPPED, "reason": StopReason.MODEL}, "end retry"),
        ({"status": RunStatus.FINISHED, "ended_at": NOW}, "new"),
        ({"status": RunStatus.ENDED, "ended_at": NOW}, "new"),
        (
            {
                "status": RunStatus.STOPPED,
                "reason": StopReason.NOTHING,
                "ended_at": NOW,
            },
            "new",
        ),
    ],
)
def test_the_page_offers_what_fits_the_state(values, actions) -> None:
    run = _run(**values)

    assert _page(_seen(run), NOW).actions == actions.split()
    assert _page(_seen(run, can_edit=False), NOW).actions == []


def test_a_draft_can_be_downloaded_by_everybody() -> None:
    assert _page(_seen(_drafted()), NOW).actions == ["new", "download"]
    assert _page(_seen(_drafted(), can_edit=False), NOW).actions == ["download"]


def test_an_old_run_does_not_hide_the_one_that_works() -> None:
    """A person looks at an earlier run while another one works."""
    shown = _page(_seen(_run(), run=_drafted()), NOW)

    assert shown.actions == ["download"]


@pytest.mark.parametrize(
    ("values", "notice"),
    [
        ({"reason": StopReason.LIMIT}, "Stopped at your limit of $5.00"),
        ({"reason": StopReason.MODEL, "problem": "HTTP 401"}, "The model has not"),
        ({"reason": StopReason.ERROR}, "The program has a fault"),
        ({"reason": StopReason.NOTHING}, "Nothing to draft types from"),
    ],
)
def test_a_stopped_run_says_why(values, notice) -> None:
    shown = _page(_seen(_run(status=RunStatus.STOPPED, **values)), NOW)

    assert shown.notice.startswith(notice)
    assert values.get("problem", "") in shown.hint


def test_a_run_without_a_worker_says_so() -> None:
    run = _run(status=RunStatus.WAITING, is_left_alone=True)

    assert _page(_seen(run), NOW).notice == "No worker takes this run"
    assert dock(_seen(run), NOW).title == "No worker takes this run"


@pytest.mark.parametrize(
    "values", [{"is_left_alone": True}, {"wish": Wish.PAUSE}], ids=["alone", "wish"]
)
def test_the_dock_can_end_a_run_that_hangs(values) -> None:
    assert dock(_seen(_run(**values)), NOW).actions == ["keep", "open"]


def test_only_a_run_that_is_over_can_be_deleted() -> None:
    active, over = history([_run(), _drafted()], NOW)

    assert (active.is_deletable, over.is_deletable) == (False, True)


def test_a_relation_that_is_left_out_is_marked() -> None:
    glimpse = Glimpse(document="M", document_id=1, relation="A in B", refused="pair")
    shown = _page(_seen(_run(glimpse=glimpse)), NOW)
    assert (shown.is_refused, shown.relation_state) == (
        True,
        "Not an allowed relation, left out",
    )

    allowed = glimpse.model_copy(update={"refused": ""})
    shown = _page(_seen(_run(glimpse=allowed)), NOW)
    assert (shown.is_refused, shown.relation_state) == (
        False,
        "Allowed relation, saved",
    )

    # Before there is an ontology, nothing is allowed or not.
    shown = _page(_seen(_run(glimpse=allowed, kind=RunKind.TYPES)), NOW)
    assert shown.relation_state == "Relation, saved"


# ── Steps ──────────────────────────────────────────────────────────────────


def _levels(seen: Snapshot) -> str:
    return " ".join(step.level for step in steps(seen))


def test_the_steps_of_a_new_project() -> None:
    seen = _seen(sources=[])

    assert _levels(seen) == "next later later later later later"
    assert [step.title for step in steps(seen)] == [
        "Read",
        "Propose",
        "Consolidate",
        "Test",
        "Workshop",
        "Release",
    ]


def test_the_documents_are_the_first_step() -> None:
    (read, *_) = steps(_seen())
    assert (read.level, read.result, read.detail) == (
        "done",
        "67 records from 21 pages",
        "5 are tables, 2 are figures",
    )

    waiting = [*DOCUMENTS, Source(id=3, name="new.pdf", is_open=True)]
    (read, *_) = steps(_seen(sources=waiting))
    assert (read.level, read.percent) == ("running", 67)
    assert read.result == "2 of 3 documents"


def test_a_draft_has_two_steps() -> None:
    run = _run(kind=RunKind.TYPES)
    assert _levels(_seen(run)) == "done running next later later later"
    assert steps(_seen(run))[1].result == "40 of 60 passages"
    assert steps(_seen(run))[1].percent == 67

    drafting = _run(kind=RunKind.TYPES, is_drafting=True, done=60)
    assert _levels(_seen(drafting)) == "done done running next later later"

    seen = _seen(_drafted(), drafted=_drafted())
    assert _levels(seen) == "done done done next later later"
    assert steps(seen)[2].result == "12 types, 17 relations"


def test_a_test_needs_the_draft_before_it() -> None:
    seen = _seen(_run(), drafted=_drafted())
    assert _levels(seen) == "done done done running next later"

    finished = _run(status=RunStatus.FINISHED, ended_at=NOW, measures=MEASURES)
    seen = _seen(finished, drafted=_drafted(), measured=finished)
    assert _levels(seen) == "done done done done next later"
    assert steps(seen)[3].result == "1 of 2 limits met"


def test_an_older_test_does_not_count_for_a_new_version() -> None:
    finished = _run(status=RunStatus.FINISHED, version="0.1.0", measures=MEASURES)
    seen = _seen(_drafted(), drafted=_drafted(), measured=finished)

    assert _levels(seen) == "done done done next later later"


@pytest.mark.parametrize(
    ("status", "level"),
    [
        (RunStatus.WAITING, "waiting"),
        (RunStatus.PAUSED, "paused"),
        (RunStatus.STOPPED, "stopped"),
        (RunStatus.ENDED, "next"),
    ],
)
def test_a_step_shows_where_its_run_is(status, level) -> None:
    run = _run(status=status, ended_at=NOW if status == RunStatus.ENDED else None)

    assert steps(_seen(run, drafted=_drafted()))[3].level == level


# ── Limits ─────────────────────────────────────────────────────────────────


def test_the_limits_are_met_or_missed() -> None:
    measured = _run(measures=MEASURES)
    rows = {row.name: row for row in limits(_seen(measured, measured=measured))}

    same = rows["Same type in every run"]
    assert (same.value, same.limit, same.state) == ("98.3%", "at least 95%", "met")
    copies = rows["Copies of one thing"]
    assert (copies.value, copies.limit, copies.state) == (
        "1.20",
        "at most 1.05",
        "missed",
    )
    assert (rows["Exact quotes"].value, rows["Exact quotes"].state) == ("–", "")


def test_a_whole_number_has_no_zero_behind_it() -> None:
    every = Measure(code="allowed_relations", label="", value=1.0, limit=0.95)
    measured = _run(measures=[every])

    assert limits(_seen(measured, measured=measured))[0].value == "100%"


def test_the_limits_are_known_before_the_first_test() -> None:
    rows = limits(_seen())

    assert len(rows) == 7
    assert {row.state for row in rows} == {""}
    assert rows[0].limit == "at least 95%"


# ── Dock ───────────────────────────────────────────────────────────────────


def _dock(run: Run | None, **values: object):
    return dock(_seen(run, **values), NOW)


def test_nothing_runs() -> None:
    shown = _dock(None)
    assert (shown.state, shown.title, shown.line) == (
        "idle",
        "No run in progress",
        "No version has been tested yet",
    )
    assert shown.actions == ["new"]
    assert _dock(None, can_edit=False).actions == []


def test_the_dock_follows_a_run() -> None:
    shown = _dock(_run(), drafted=_drafted())

    assert (shown.state, shown.title, shown.line) == (
        "running",
        "Testing version 0.2.0",
        "Reading Pump manual, page 26",
    )
    assert (shown.count, shown.cost) == ("40 of 60 passages", "$0.20")
    assert [step.percent for step in shown.steps] == [100, 100, 100, 67, 0, 0]
    assert [step.is_current for step in shown.steps].index(True) == 3
    assert shown.actions == ["open"]


def test_a_paused_run_says_who_and_where() -> None:
    run = _run(status=RunStatus.PAUSED, halted_by="Amir")
    shown = _dock(run)

    assert (shown.state, shown.title, shown.line) == (
        "paused",
        "Amir paused the test",
        "Continues at passage 41",
    )
    assert shown.actions == ["resume"]
    assert _dock(run, can_edit=False).actions == ["open"]
    # The account of this person was deleted.
    assert _dock(_run(status=RunStatus.PAUSED)).title == "Test of 0.2.0 is paused"


def test_a_run_at_its_limit_waits_for_a_person() -> None:
    run = _run(status=RunStatus.STOPPED, reason=StopReason.LIMIT)
    shown = _dock(run)

    assert (shown.state, shown.title, shown.line) == (
        "stopped",
        "Stopped at your limit of $5.00",
        "Saved up to passage 40",
    )
    assert shown.actions == ["keep", "raise"]
    other = _run(status=RunStatus.STOPPED, reason=StopReason.MODEL)
    assert _dock(other).actions == ["keep", "retry"]
    assert _dock(run, can_edit=False).actions == ["open"]


def test_a_finished_run_is_shown_for_a_day() -> None:
    drafted = _drafted()
    shown = _dock(drafted, drafted=drafted)
    assert (shown.state, shown.title, shown.line) == (
        "finished",
        "Version 0.2.0 is drafted",
        "12 types, 17 relations",
    )
    assert shown.actions == ["download", "open"]

    later = dock(_seen(drafted, drafted=drafted), NOW + timedelta(days=1))
    assert (later.state, later.line) == ("idle", "Version 0.2.0 is drafted")


def test_a_run_that_was_ended_leaves_the_dock() -> None:
    ended = _run(status=RunStatus.ENDED, ended_at=NOW)
    measured = _run(id=5, status=RunStatus.FINISHED, measures=MEASURES)

    shown = _dock(ended, measured=measured, drafted=_drafted())

    assert shown.state == "idle"
    assert shown.line == "Version 0.2.0 keeps 1 of 2 limits"


# ── Earlier runs ───────────────────────────────────────────────────────────


def test_the_list_of_earlier_runs() -> None:
    first, second = history([_run(), _drafted()], NOW)

    assert (first.title, first.state) == ("Test of 0.2.0", "running")
    assert (first.started, first.passages) == ("Lena K., 4 minutes ago", "40 of 60")
    assert (second.title, second.found, second.cost) == (
        "Draft of 0.2.0",
        "120 things, 30 relations",
        "$0.20",
    )
