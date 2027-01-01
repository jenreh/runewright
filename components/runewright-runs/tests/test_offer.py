"""What the dialog "New analysis" offers."""

import pytest
from runewright_runs.backend.models import Options, RunKind, Source
from runewright_runs.backend.offer import Offer, offer, readable

from tests.support.runs import HAIKU, ONTOLOGY, OWN, SHOWN_HAIKU, SHOWN_OWN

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
        "models": [SHOWN_HAIKU, SHOWN_OWN],
        "version": "0.1.0",
        "ontology": ONTOLOGY,
        "cost_limit": 5,
    }
    return Options.model_validate(known | values)


def _offer(
    options: Options, kind: RunKind, chosen: list[int], model: str = HAIKU.spec.key
) -> Offer:
    return offer(options, kind, chosen, passes=1, model=model)


def test_each_document_says_what_a_run_can_read() -> None:
    shown = _offer(_options(), RunKind.READ, [1, 2, 4])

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
    shown = _offer(_options(), RunKind.TYPES, [1, 2])

    assert shown.documents[1].size == "2 passages"
    assert shown.summary == "3 passages in 2 documents"


def test_all_documents_that_can_be_read() -> None:
    assert readable(_options(), RunKind.READ) == [1]
    assert readable(_options(), RunKind.TYPES) == [1, 2]
    assert _offer(_options(), RunKind.READ, [1]).has_all
    assert not _offer(_options(), RunKind.TYPES, [1]).has_all


@pytest.mark.parametrize(
    ("values", "chosen", "start"),
    [
        ({}, [1], ""),
        ({"is_busy": True}, [1], "Another run is still active"),
        ({"models": []}, [1], "No model is set up"),
        ({"models": [SHOWN_OWN]}, [1], "This model is no longer offered"),
        ({"version": "", "ontology": None}, [1], "There is no version"),
        ({}, [], "Choose at least one document"),
        ({}, [3], "Choose at least one document"),
    ],
)
def test_the_dialog_says_why_a_run_cannot_start(values, chosen, start) -> None:
    refusal = _offer(_options(**values), RunKind.READ, chosen).refusal

    assert refusal.startswith(start)
    assert bool(refusal) == bool(start)


def test_the_version_has_a_name() -> None:
    assert _offer(_options(), RunKind.READ, [1]).version == "Version 0.1.0"

    new = _options(version="", ontology=None)
    assert _offer(new, RunKind.TYPES, [1]).version == "No version yet"


def test_each_model_says_who_gets_the_documents() -> None:
    hosted = _offer(_options(), RunKind.READ, [1])
    own = _offer(_options(), RunKind.READ, [1], OWN.spec.key)

    assert [each.label for each in hosted.models] == [
        "Haiku 5.5 · Anthropic",
        "Own Gemma · own computer",
    ]
    assert hosted.receiver == "The documents are sent to Anthropic."
    assert own.receiver == "The documents stay on your own computers."
    assert own.cost == "This model costs nothing."


def test_without_a_model_nothing_is_said_about_its_cost() -> None:
    shown = _offer(_options(models=[]), RunKind.READ, [1], "")

    assert (shown.models, shown.receiver, shown.cost) == ([], "", "")
