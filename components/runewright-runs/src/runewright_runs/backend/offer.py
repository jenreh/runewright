"""What the dialog "New analysis" offers. All rules here need no database."""

from collections.abc import Sequence

from runewright.base import DomainModel
from runewright_models import LanguageModel
from runewright_ui.texts import text

from runewright_runs.backend.estimate import Estimate, estimate
from runewright_runs.backend.models import NewRun, Options, Refusal, RunKind, Source
from runewright_runs.backend.words import counted, dollars


class DocumentChoice(DomainModel):
    """A document in the dialog."""

    id: int
    name: str
    state: str = ""
    """Why a run cannot read the document, or nothing."""

    size: str = ""
    is_chosen: bool = False


class ModelChoice(DomainModel):
    """A model in the dialog, as the field of Mantine wants it."""

    value: str
    label: str


class Offer(DomainModel):
    """The dialog for the choices that a person has made so far."""

    documents: list[DocumentChoice] = []
    has_all: bool = False
    version: str = ""
    models: list[ModelChoice] = []
    receiver: str = ""
    """Who gets the text of the documents."""

    summary: str = ""
    cost: str = ""
    refusal: str = ""
    """Why the run cannot start, or nothing."""


def refusal_text(reason: Refusal) -> str:
    """Say why something does not work and what helps."""
    return text(f"run.refusal.{reason}")


def readable(options: Options, kind: RunKind) -> list[int]:
    """Return the documents that this kind of run can read."""
    return [
        each.id for each in options.sources if not each.is_open and each.count(kind)
    ]


def _state(source: Source, kind: RunKind) -> str:
    if source.is_open:
        return text("start.document_open")
    if source.count(kind):
        return ""
    return text("start.document_tables" if source.tables else "start.document_empty")


def _choice(model: LanguageModel) -> ModelChoice:
    # Two models can have the same name, but then other people get the text.
    place = model.receiver or text("start.own_computer")
    return ModelChoice(value=model.key, label=f"{model.title} · {place}")


def _receiver(model: LanguageModel) -> str:
    if model.receiver:
        return text("start.goes_to", receiver=model.receiver)
    return text("start.stays")


def _refusal(
    options: Options,
    kind: RunKind,
    chosen: Sequence[int],
    model: LanguageModel | None,
) -> str:
    reasons = {
        Refusal.ALREADY_RUNS: options.is_busy,
        Refusal.NO_MODEL: not options.models,
        Refusal.MODEL_GONE: model is None,
        Refusal.NO_VERSION: kind == RunKind.READ and not options.version,
        Refusal.NO_DOCUMENTS: not chosen,
    }
    return next((refusal_text(each) for each, holds in reasons.items() if holds), "")


def _cost(options: Options, costs: Estimate) -> str:
    if not costs.cost:
        return text("start.cost_free") if costs.passages else ""
    # A cent is the least that a person has to think about.
    amount = dollars(max(costs.cost, 0.01))
    return text("start.cost", dollars=amount, limit=dollars(options.cost_limit))


def offer(
    options: Options, kind: RunKind, chosen: Sequence[int], *, passes: int, model: str
) -> Offer:
    """Return the dialog. Documents that cannot be read are never chosen."""
    possible = readable(options, kind)
    chosen = [id_ for id_ in possible if id_ in chosen]
    costs = Estimate()
    if chosen:
        new = NewRun(kind=kind, documents=chosen, passes=passes, model=model)
        costs = estimate(options, new)
    asked = options.find_model(model)
    is_known = kind == RunKind.TYPES or options.version
    return Offer(
        documents=[
            DocumentChoice(
                id=each.id,
                name=each.name,
                state=_state(each, kind),
                size=(
                    counted("run.passages_count", each.count(kind))
                    if each.id in possible
                    else ""
                ),
                is_chosen=each.id in chosen,
            )
            for each in options.sources
        ],
        has_all=chosen == possible,
        version=(
            text("run.step.version", version=options.version)
            if options.version
            else text("start.no_version")
        ),
        models=[_choice(each) for each in options.models],
        receiver=_receiver(asked) if asked else "",
        summary=text(
            "start.sum",
            passages=counted("run.passages_count", costs.passages),
            documents=counted("start.documents_count", costs.documents),
        ),
        cost=_cost(options, costs) if is_known and asked else "",
        refusal=_refusal(options, kind, chosen, asked),
    )
