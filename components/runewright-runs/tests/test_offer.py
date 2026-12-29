"""What the dialog "New analysis" offers."""

import pytest
from runewright_runs.backend.models import Options, RunKind, Source
from runewright_runs.backend.offer import offer, readable

from tests.support.runs import ONTOLOGY

DOCUMENTS = [
    Source(id=1, name="manual.pdf", passages=1),
    Source(id=2, name="parts.csv", tables=2),
    Source(id=3, name="plan.png"),
    Source(id=4, name="new.pdf", is_open=True),
]


def _options(**values: object) -> Options:
    known = {
        "sources": DOCUMENTS,
        "characters": {1: 2_000},
        "questions": [],
        "model": "anthropic:claude-haiku-5-5",
        "version": "0.1.0",
        "ontology": ONTOLOGY,
        "cost_limit": 5,
    }
    return Options.model_validate(known | values)


def test_each_document_says_what_a_run_can_read() -> None:
    shown = offer(_options(), RunKind.READ, [1, 2, 4], passes=1)

    assert [(d.name, d.state, d.size) for d in shown.documents] == [
        ("manual.pdf", "", "1 passage"),
        ("parts.csv", "only has tables", ""),
        ("plan.png", "has no text", ""),
        ("new.pdf", "is still read", ""),
    ]
    assert [d.is_chosen for d in shown.documents] == [True, False, False, False]
    assert shown.summary == "1 passage in 1 document"
    assert shown.cost.startswith("About $0.01")
    assert shown.cost.endswith("The run stops at $5.00.")


def test_a_draft_also_offers_tables() -> None:
    shown = offer(_options(), RunKind.TYPES, [1, 2], passes=1)

    assert shown.documents[1].size == "2 passages"
    assert shown.summary == "3 passages in 2 documents"


def test_all_documents_that_can_be_read() -> None:
    assert readable(_options(), RunKind.READ) == [1]
    assert readable(_options(), RunKind.TYPES) == [1, 2]
    assert offer(_options(), RunKind.READ, [1], passes=1).has_all
    assert not offer(_options(), RunKind.TYPES, [1], passes=1).has_all


@pytest.mark.parametrize(
    ("values", "chosen", "start"),
    [
        ({}, [1], ""),
        ({"is_busy": True}, [1], "Another run is still active"),
        ({"model": ""}, [1], "No model is set"),
        ({"version": "", "ontology": None}, [1], "There is no version"),
        ({}, [], "Choose at least one document"),
        ({}, [3], "Choose at least one document"),
    ],
)
def test_the_dialog_says_why_a_run_cannot_start(values, chosen, start) -> None:
    refusal = offer(_options(**values), RunKind.READ, chosen, passes=1).refusal

    assert refusal.startswith(start)
    assert bool(refusal) == bool(start)


def test_the_model_and_the_version_have_names() -> None:
    shown = offer(_options(), RunKind.READ, [1], passes=1)
    assert (shown.model, shown.version) == (
        "Haiku 5.5, set for this project",
        "Version 0.1.0",
    )

    new = offer(_options(version="", ontology=None, model=""), RunKind.TYPES, [1], 1)
    assert (new.model, new.version) == ("Not set", "No version yet")


def test_a_model_of_your_own_costs_nothing() -> None:
    local = _options(model="gemma3:12b@http://127.0.0.1:8000/v1")

    assert offer(local, RunKind.READ, [1], passes=1).cost == (
        "The model runs on your own computer and costs nothing."
    )
