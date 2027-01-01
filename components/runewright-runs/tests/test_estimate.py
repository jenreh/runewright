"""What a new run costs, before it starts."""

import pytest
from runewright_models import LanguageModel
from runewright_runs.backend.estimate import estimate
from runewright_runs.backend.models import NewRun, Options, RunKind, Source

from tests.support.runs import GATEWAY, HAIKU, ONTOLOGY, OWN, SHOWN_HAIKU, SHOWN_OWN

DOCUMENTS = [
    Source(id=1, name="manual.pdf", passages=60, tables=4),
    Source(id=2, name="list.csv", tables=1),
    Source(id=3, name="new.pdf", is_open=True),
]


SHOWN_GATEWAY = LanguageModel(id=3, spec=GATEWAY.spec, title="Gateway")


def _options(**values: object) -> Options:
    known = {
        "sources": DOCUMENTS,
        "characters": {1: 64_000, 2: 4_000},
        "questions": [],
        "models": [SHOWN_HAIKU, SHOWN_OWN, SHOWN_GATEWAY],
        "version": "0.1.0",
        "ontology": ONTOLOGY,
        "cost_limit": 5,
    }
    return Options.model_validate(known | values)


def _new(kind: RunKind = RunKind.READ, **values: object) -> NewRun:
    known = {"kind": kind, "documents": [1, 2], "model": HAIKU.spec.key}
    return NewRun.model_validate(known | values)


def test_only_the_chosen_documents_count() -> None:
    both = estimate(_options(), _new())
    one = estimate(_options(), _new(documents=[1]))

    assert (one.passages, one.documents) == (60, 1)
    # The second document only has a table, and no model reads the rows of a table.
    assert both == one
    assert one.cost > 0


def test_a_draft_also_looks_at_the_tables() -> None:
    both = estimate(_options(), _new(RunKind.TYPES))

    assert (both.passages, both.documents) == (65, 2)


def test_a_document_without_text_costs_nothing() -> None:
    assert estimate(_options(), _new(documents=[3])).cost == 0


def test_a_second_pass_costs_more_than_the_first() -> None:
    """It also reads what the first one found."""
    once = estimate(_options(), _new(passes=1)).cost

    assert estimate(_options(), _new(passes=2)).cost > 2 * once


def test_every_request_has_its_own_price() -> None:
    """A long prompt costs five times more, but only if it is one request."""
    few, many = (
        estimate(
            _options(
                sources=[Source(id=1, name="manual.pdf", passages=passages)],
                characters={1: 1_000 * passages},
            ),
            _new(),
        ).cost
        for passages in (60, 6_000)
    )

    assert many == pytest.approx(100 * few)


def test_a_draft_also_pays_for_the_types() -> None:
    table = estimate(_options(), _new(RunKind.TYPES, documents=[2]))
    both = estimate(_options(version="", ontology=None), _new(RunKind.TYPES))

    # One table costs nearly nothing, but the draft is still written.
    assert table.cost > 0.005
    assert both.cost > table.cost


def test_a_model_of_your_own_is_free() -> None:
    assert estimate(_options(), _new(model=OWN.spec.key)).cost == 0


def test_a_price_that_was_set_counts() -> None:
    """The gateway takes ten times the list price of Haiku, for both kinds of runs."""
    for kind in RunKind:
        listed = estimate(_options(), _new(kind)).cost
        ours = estimate(_options(), _new(kind, model=GATEWAY.spec.key)).cost

        assert ours == pytest.approx(10 * listed)
