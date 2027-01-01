"""The page Runs and its dock have the parts of section 4.6 of the UI spec."""

import re
from datetime import UTC, datetime
from itertools import product

import pytest
from runewright_runs.backend import overview
from runewright_runs.backend.models import (
    Run,
    RunKind,
    RunStatus,
    Snapshot,
    StopReason,
)
from runewright_runs.components.dialogs import limit_dialog, new_run_dialog
from runewright_runs.components.dock import project_dock
from runewright_runs.components.runs_page import runs_page_content
from runewright_ui.texts import text

PAGE = str(runs_page_content())
DOCK = str(project_dock(is_run_page=False))
NOW = datetime(2026, 12, 29, tzinfo=UTC)
_OFFERED = re.compile(r'actions"\]\.includes\("(\w+)"\)')


@pytest.mark.parametrize(
    "key",
    [
        "run.steps",
        "run.things",
        "run.relations",
        "run.spent",
        "run.beat",
        "run.limits",
        "run.met",
        "run.missed",
        "run.check",
        "run.earlier",
        "run.none",
        "run.missing",
    ],
)
def test_the_page_has_the_part(key: str) -> None:
    assert text(key) in PAGE


def test_each_action_has_a_button() -> None:
    """The rules name the actions, so a new one could be forgotten here."""
    on_page: set[str] = set()
    in_dock = set(overview.dock(Snapshot(can_edit=True), NOW).actions)
    for kind, status, reason in product(RunKind, RunStatus, ["", *StopReason]):
        is_over = status in {RunStatus.FINISHED, RunStatus.ENDED}
        run = Run(
            id=1,
            kind=kind,
            status=status,
            reason=reason,
            model="gemma3:12b",
            cost_limit=5,
            created=NOW,
            ended_at=NOW if is_over else None,
        )
        seen = Snapshot(last=run, run=run, can_edit=True)
        shown = overview.page(seen, NOW)
        on_page |= set(shown.actions if shown else [])
        in_dock |= set(overview.dock(seen, NOW).actions)

    assert on_page == set(_OFFERED.findall(PAGE))
    assert in_dock == set(_OFFERED.findall(DOCK))


def test_a_run_can_be_deleted_after_a_question() -> None:
    assert text("run.delete_hint") in PAGE
    assert "delete" in PAGE


def test_the_text_of_a_document_is_never_html() -> None:
    for part in (PAGE, DOCK):
        assert "dangerouslySetInnerHTML" not in part


def test_a_passage_has_its_own_language() -> None:
    """A screen reader has to know it, because the page can have another one."""
    assert re.search(r'lang:[^,]*"language"', PAGE)


def test_a_document_that_cannot_be_read_cannot_be_chosen() -> None:
    dialog = str(new_run_dialog())

    assert re.search(r'disabled:[^,]*"state"', dialog)
    assert text("start.test_locked") in dialog


def test_the_limit_is_a_number_in_a_form() -> None:
    dialog = str(limit_dialog())

    assert 'name:"limit"' in dialog
    assert text("run.limit_save") in dialog


def test_the_links_to_earlier_runs_also_work_below_a_path() -> None:
    """The router adds the path of the app, and a plain address does not have it."""
    assert "/runs/" in PAGE
    assert not re.search(r'href:\s*\(?["`]/', PAGE)
