"""What a new run costs, roughly. The run itself counts exactly and has a limit."""

from typing import Final

from runewright.base import DomainModel
from runewright.models import price_of
from runewright.ontology import Ontology
from runewright_models import LanguageModel

from runewright_runs.backend.models import NewRun, Options, RunKind

_CHARACTERS_PER_TOKEN: Final = 2.5
"""The number from the page of Anthropic about the size of the context."""

_READ_TASK: Final = 600
"""The length of the task that is the same for every ontology, in characters."""

_READ_ANSWER: Final = 250
_NOTICE_TASK: Final = 1_400
_NOTICE_ANSWER: Final = 400
_DRAFT_TEXT: Final = 25_000
_DRAFT_ANSWER: Final = 10_000
"""Typical numbers of tokens. A long answer or a hard document needs more."""


class Estimate(DomainModel):
    """What a run has to read, and what this costs."""

    passages: int = 0
    documents: int = 0
    cost: float = 0
    """In dollars. A model on the own computer costs nothing without a price."""


def _cost(model: LanguageModel, prompt: int, answer: int) -> float:
    return float(price_of(model.key, prompt, answer, model.spec.price))


def _cost_of_reading(
    model: LanguageModel, ontology: Ontology, passes: int, passage: int
) -> float:
    """Return what one passage costs. A second pass also gets the first answer."""
    card = ontology.card()
    prompt = passage + round((_READ_TASK + len(card)) / _CHARACTERS_PER_TOKEN)
    return sum(
        _cost(model, prompt + earlier * _READ_ANSWER, _READ_ANSWER)
        for earlier in range(passes)
    )


def estimate(options: Options, new: NewRun) -> Estimate:
    """Return what the chosen documents cost.

    A long request costs more for each token, so every request has its own price.
    """
    chosen = [
        source
        for source in options.sources
        if source.id in new.documents and source.count(new.kind)
    ]
    passages = sum(source.count(new.kind) for source in chosen)
    if not passages:
        return Estimate()
    characters = sum(options.characters.get(source.id, 0) for source in chosen)
    passage = round(characters / passages / _CHARACTERS_PER_TOKEN)
    model = options.find_model(new.model)
    cost = 0.0
    if model and new.kind == RunKind.TYPES:
        each = _cost(model, passage + _NOTICE_TASK, _NOTICE_ANSWER)
        cost = passages * each + _cost(model, _DRAFT_TEXT, _DRAFT_ANSWER)
    elif model and options.ontology:
        ontology = Ontology.model_validate(options.ontology)
        cost = passages * _cost_of_reading(model, ontology, new.passes, passage)
    return Estimate(passages=passages, documents=len(chosen), cost=cost)
